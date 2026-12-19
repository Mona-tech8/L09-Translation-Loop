"""Automated BIU L09 translation-loop runner supporting Versions A and B."""

from __future__ import annotations

import argparse
from concurrent.futures import ThreadPoolExecutor, as_completed
import pathlib
import sys
import threading
import time
from typing import Any

import judge_tools
import loop_helpers as lh

ROOT = pathlib.Path(__file__).resolve().parent


def run_single_loop(
    item: dict[str, Any],
    version: str,
    model: Any,
    embed_lock: threading.Lock,
    rate_lock: threading.Lock,
) -> dict[str, Any]:
    """Execute 3 isolated translation hops + local metrics + blind LLM judge."""
    t0 = time.perf_counter()
    original = (ROOT / "texts" / f"{item['text']}.txt").read_text(encoding="utf-8").strip()
    noisy = lh.apply_condition_noise(original, item["noise"], float(item["level"]), int(item["seed"]))

    hop_fr = lh.call_agy("translator-fr", lh.TRANSLATION_MODEL, noisy, rate_limit_lock=rate_lock)
    hop_he = lh.call_agy("translator-he", lh.TRANSLATION_MODEL, hop_fr["response"], rate_limit_lock=rate_lock)
    hop_en = lh.call_agy("translator-en", lh.TRANSLATION_MODEL, hop_he["response"], rate_limit_lock=rate_lock)

    with embed_lock:
        metrics_raw = judge_tools.evaluate_texts(original, hop_en["response"], model=model)

    judge_prompt = lh.format_judge_prompt(
        original, hop_en["response"], metrics_raw["cosine_similarity"], metrics_raw["levenshtein_similarity"]
    )
    hop_judge = lh.call_agy("judge", lh.JUDGE_MODEL, judge_prompt, rate_limit_lock=rate_lock)
    judge_parsed = lh.parse_judge_response(
        hop_judge["response"], metrics_raw["cosine_similarity"], metrics_raw["levenshtein_similarity"]
    )

    calls = {"fr": hop_fr, "he": hop_he, "en": hop_en, "judge": hop_judge}
    return lh.build_run_record(
        item, version, original, noisy, calls, metrics_raw, judge_parsed, time.perf_counter() - t0
    )


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Run BIU L09 translation loop grid.")
    parser.add_argument("--version", choices=("A", "B"), required=True)
    parser.add_argument("--workers", type=int, default=4, help="Parallel workers (1-4).")
    parser.add_argument("--smoke-test", action="store_true", help="Run only t1__none__0.0.")
    parser.add_argument("--only", nargs="*", default=None, help="Run specific loop IDs only.")
    return parser


def main(argv: list[str] | None = None) -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    args = build_parser().parse_args(argv)
    workers = max(1, min(4, args.workers))

    lh.sync_translator_prompts(ROOT, args.version)
    grid = lh.build_grid()
    ordered_ids = [item["id"] for item in grid]
    jsonl_path = ROOT / "runs" / f"log-{args.version}.jsonl"
    csv_path = ROOT / "results" / f"{args.version}.csv"

    records_by_id = lh.load_completed_records(jsonl_path)
    if records_by_id:
        lh.write_csv_atomic(records_by_id, csv_path, ordered_ids)

    targets = grid[:1] if args.smoke_test else grid
    if args.only:
        allowed = set(args.only)
        targets = [item for item in grid if item["id"] in allowed]
    pending = [item for item in targets if item["id"] not in records_by_id]

    print(
        f"Version {args.version} | targets={len(targets)} | done={len(targets) - len(pending)} "
        f"| pending={len(pending)} | workers={workers}",
        flush=True,
    )
    if not pending:
        return 0

    encoder = judge_tools.load_model()
    embed_lock, io_lock, rate_lock = threading.Lock(), threading.Lock(), threading.Lock()
    failures: list[tuple[str, str]] = []

    with ThreadPoolExecutor(max_workers=workers) as pool:
        future_map = {
            pool.submit(run_single_loop, item, args.version, encoder, embed_lock, rate_lock): item
            for item in pending
        }
        for future in as_completed(future_map):
            item = future_map[future]
            try:
                rec = future.result()
                lh.save_record_incremental(rec, records_by_id, jsonl_path, csv_path, ordered_ids, io_lock)
                j, m = rec["judge_response"], rec["metrics"]
                print(
                    f"[{len(records_by_id)}/{len(grid)}] DONE {rec['id']} | "
                    f"cos={m['cosine_sim']:.4f} lev={m['levenshtein_sim']:.4f} "
                    f"judge={j['score']}/5 meaning={j['meaning_preserved']} ({rec['seconds']:.1f}s)",
                    flush=True,
                )
            except Exception as exc:
                failures.append((item["id"], str(exc)))
                print(f"FAILED {item['id']}: {exc}", flush=True)

    if failures:
        print(f"Completed with {len(failures)} failure(s): {failures}", flush=True)
        return 1
    print(f"All requested runs succeeded ({len(records_by_id)}/{len(grid)} total).", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
