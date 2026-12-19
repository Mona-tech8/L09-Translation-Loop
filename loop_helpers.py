"""Helper utilities for running isolated Antigravity CLI translation loops."""

from __future__ import annotations

import csv
import json
import os
import pathlib
import re
import subprocess
import threading
import time
from typing import Any

import noise

TRANSLATION_MODEL = "gemini-4-hydrogen-medium"
JUDGE_MODEL = "gemini-4-neon-high"
NOISE_SEED = 42
TEXT_IDS: tuple[str, ...] = ("t1", "t2", "t3", "t4")
CONDITIONS: tuple[tuple[str, float], ...] = (
    ("none", 0.0),
    ("char", 0.2),
    ("char", 0.4),
    ("word", 0.2),
    ("word", 0.4),
)
CSV_COLUMNS: tuple[str, ...] = (
    "id",
    "text",
    "noise",
    "level",
    "cosine_sim",
    "levenshtein_sim",
    "judge_score",
    "meaning_preserved",
    "input_tokens",
    "output_tokens",
    "cost_usd",
    "seconds",
)
AGENT_DESCRIPTIONS: dict[str, str] = {
    "translator-fr": "Independent English-to-French translator for the BIU L09 translation loop.",
    "translator-he": "Independent French-to-Hebrew translator for the BIU L09 translation loop.",
    "translator-en": "Independent Hebrew-to-English translator for the BIU L09 translation loop.",
}
JUDGE_SCHEMA_STR = json.dumps(
    {
        "type": "object",
        "properties": {
            "score": {"type": "integer", "minimum": 0, "maximum": 5},
            "meaning_preserved": {"type": "boolean"},
            "names_ok": {"type": "boolean"},
            "numbers_ok": {"type": "boolean"},
            "negation_ok": {"type": "boolean"},
            "invented": {"type": "boolean"},
            "cosine_sim": {"type": "number"},
            "levenshtein_sim": {"type": "number"},
            "reason": {"type": "string"},
        },
        "required": [
            "score",
            "meaning_preserved",
            "names_ok",
            "numbers_ok",
            "negation_ok",
            "invented",
            "cosine_sim",
            "levenshtein_sim",
            "reason",
        ],
        "additionalProperties": False,
    },
    separators=(",", ":"),
)


def make_run_id(text_id: str, noise_type: str, level: float) -> str:
    return f"{text_id}__{noise_type}__{level:.1f}"


def build_grid() -> list[dict[str, Any]]:
    grid: list[dict[str, Any]] = []
    for text_id in TEXT_IDS:
        for noise_type, level in CONDITIONS:
            grid.append(
                {
                    "id": make_run_id(text_id, noise_type, level),
                    "text": text_id,
                    "noise": noise_type,
                    "level": level,
                    "seed": NOISE_SEED,
                }
            )
    return grid


def sync_translator_prompts(root: pathlib.Path, version: str) -> dict[str, str]:
    """Sync agents/translator-*.md bodies from versions/<version>/translator-*.md."""
    prompts: dict[str, str] = {}
    for name, desc in AGENT_DESCRIPTIONS.items():
        src = root / "versions" / version / f"{name}.md"
        if not src.exists():
            raise FileNotFoundError(f"Missing prompt file for version {version}: {src}")
        body = src.read_text(encoding="utf-8").strip()
        if not body:
            raise ValueError(f"Prompt file is empty: {src}")
        frontmatter = (
            f"---\n"
            f"name: {name}\n"
            f"description: {desc}\n"
            f"mainAgent: true\n"
            f"tools: []\n"
            f"---\n\n"
            f"{body}\n"
        )
        (root / "agents" / f"{name}.md").write_text(frontmatter, encoding="utf-8")
        prompts[name] = body
    return prompts


def apply_condition_noise(text: str, noise_type: str, level: float, seed: int) -> str:
    if noise_type == "none" or level == 0.0:
        return text
    if noise_type == "char":
        return noise.char_noise(text, level, seed)
    if noise_type == "word":
        return noise.word_noise(text, level, seed)
    raise ValueError(f"Unsupported noise type: {noise_type}")


def call_agy(
    agent: str,
    model: str,
    prompt_text: str,
    json_schema: str | None = None,
    max_retries: int = 4,
    rate_limit_lock: threading.Lock | None = None,
) -> dict[str, Any]:
    """Invoke a fresh, stateless agy CLI print session and return parsed metadata."""
    cmd = [
        "agy",
        "--agent",
        agent,
        "--model",
        model,
        "--output-format",
        "json",
        "--disable-slash-commands",
    ]
    if json_schema is not None:
        cmd.extend(["--json-schema", json_schema])
    cmd.extend(["-p", prompt_text])

    last_err = ""
    for attempt in range(1, max_retries + 1):
        t0 = time.perf_counter()
        proc = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8")
        elapsed = time.perf_counter() - t0
        if proc.returncode == 0 and proc.stdout.strip():
            try:
                outer = json.loads(proc.stdout)
                response_text = str(outer.get("response", "")).strip()
                if response_text:
                    return {
                        "agent": agent,
                        "model": model,
                        "conversation_id": outer.get("conversation_id"),
                        "status": outer.get("status"),
                        "num_turns": outer.get("num_turns"),
                        "duration_seconds": outer.get("duration_seconds", round(elapsed, 3)),
                        "usage": outer.get("usage"),
                        "cost_usd": outer.get("cost_usd"),
                        "response": response_text,
                        "attempts": attempt,
                    }
                last_err = "Empty response field in agy JSON output."
            except json.JSONDecodeError as exc:
                last_err = f"Invalid JSON from agy: {exc}; stdout={proc.stdout[:200]!r}"
        else:
            last_err = f"rc={proc.returncode}; stderr={proc.stderr.strip()[:300]}"

        backoff = min(30.0, 2.0 ** attempt)
        is_rate_limit = bool(re.search(r"429|rate.?limit|quota|resource.?exhausted", last_err, re.I))
        if is_rate_limit and rate_limit_lock is not None:
            with rate_limit_lock:
                time.sleep(backoff * 1.5)
        elif attempt < max_retries:
            time.sleep(backoff)

    raise RuntimeError(f"agy call failed for agent={agent}, model={model}: {last_err}")


def format_judge_prompt(
    original_text: str,
    final_english: str,
    cosine_sim: float,
    levenshtein_sim: float,
) -> str:
    return (
        f"Original English text:\n{original_text}\n\n"
        f"Final English back-translation:\n{final_english}\n\n"
        f"Locally computed similarity metrics:\n"
        f"- cosine_sim: {cosine_sim:.6f}\n"
        f"- levenshtein_sim: {levenshtein_sim:.6f}"
    )


def parse_judge_response(raw: str, cosine_sim: float, levenshtein_sim: float) -> dict[str, Any]:
    cleaned = raw.strip()
    if cleaned.startswith("```"):
        cleaned = re.sub(r"^```(?:json)?\s*|\s*```$", "", cleaned, flags=re.S).strip()
    try:
        data = json.loads(cleaned)
    except json.JSONDecodeError:
        start = cleaned.find("{")
        if start == -1:
            raise
        data, _ = json.JSONDecoder().raw_decode(cleaned[start:])
    required = {
        "score",
        "meaning_preserved",
        "names_ok",
        "numbers_ok",
        "negation_ok",
        "invented",
        "cosine_sim",
        "levenshtein_sim",
        "reason",
    }
    missing = required - set(data.keys())
    if missing:
        raise ValueError(f"Judge JSON missing keys: {sorted(missing)}")
    expected_score = (
        int(bool(data["meaning_preserved"]))
        + int(bool(data["names_ok"]))
        + int(bool(data["numbers_ok"]))
        + int(bool(data["negation_ok"]))
        + int(not bool(data["invented"]))
    )
    if int(data["score"]) != expected_score:
        data["raw_score"] = data["score"]
        data["score"] = expected_score
    data["cosine_sim"] = round(float(cosine_sim), 6)
    data["levenshtein_sim"] = round(float(levenshtein_sim), 6)
    return data


def build_run_record(
    item: dict[str, Any],
    version: str,
    original_text: str,
    noisy_input: str,
    calls: dict[str, dict[str, Any]],
    metrics_raw: dict[str, Any],
    judge_parsed: dict[str, Any],
    elapsed: float,
) -> dict[str, Any]:
    metrics = {
        "cosine_sim": metrics_raw["cosine_similarity"],
        "cosine_distance": metrics_raw["cosine_distance"],
        "levenshtein_sim": metrics_raw["levenshtein_similarity"],
        "levenshtein_distance": metrics_raw["levenshtein_distance"],
        "embedding_model": metrics_raw["model"],
    }
    return {
        "id": item["id"],
        "version": version,
        "text": item["text"],
        "noise": item["noise"],
        "level": float(item["level"]),
        "seed": int(item["seed"]),
        "models": {
            "translator": TRANSLATION_MODEL,
            "judge": JUDGE_MODEL,
            "embedding": metrics_raw["model"],
        },
        "conversation_ids": {k: v["conversation_id"] for k, v in calls.items()},
        "original_text": original_text,
        "noisy_input": noisy_input,
        "french": calls["fr"]["response"],
        "hebrew": calls["he"]["response"],
        "final_output": calls["en"]["response"],
        "metrics": metrics,
        "judge_response": judge_parsed,
        "usage": {
            k: {
                "usage": v["usage"],
                "cost_usd": v["cost_usd"],
                "duration_seconds": v["duration_seconds"],
                "attempts": v["attempts"],
            }
            for k, v in calls.items()
        },
        "usage_totals": sum_usage_totals(calls),
        "seconds": round(elapsed, 3),
    }


def sum_usage_totals(calls: dict[str, dict[str, Any]]) -> dict[str, int | float | None]:
    in_vals, out_vals, cost_vals = [], [], []
    for call in calls.values():
        usage = call.get("usage") or {}
        in_tok = usage.get("input_tokens")
        out_tok = usage.get("output_tokens")
        cost = call.get("cost_usd")
        in_vals.append(in_tok if isinstance(in_tok, int) else None)
        out_vals.append(out_tok if isinstance(out_tok, int) else None)
        cost_vals.append(cost if isinstance(cost, (int, float)) else None)
    return {
        "input_tokens": sum(in_vals) if all(v is not None for v in in_vals) else None,
        "output_tokens": sum(out_vals) if all(v is not None for v in out_vals) else None,
        "cost_usd": round(sum(cost_vals), 6) if all(v is not None for v in cost_vals) else None,
    }


def load_completed_records(jsonl_path: pathlib.Path) -> dict[str, dict[str, Any]]:
    records: dict[str, dict[str, Any]] = {}
    if not jsonl_path.exists():
        return records
    for line in jsonl_path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            rec = json.loads(line)
            if isinstance(rec, dict) and rec.get("id") and rec.get("judge_response"):
                records[str(rec["id"])] = rec
        except json.JSONDecodeError:
            continue
    return records


def _csv_val(value: Any) -> str:
    return "null" if value is None else str(value)


def write_csv_atomic(
    records_by_id: dict[str, dict[str, Any]],
    csv_path: pathlib.Path,
    ordered_ids: list[str],
) -> None:
    csv_path.parent.mkdir(parents=True, exist_ok=True)
    tmp_path = csv_path.with_suffix(".csv.tmp")
    with tmp_path.open("w", encoding="utf-8", newline="") as fh:
        writer = csv.writer(fh)
        writer.writerow(CSV_COLUMNS)
        for run_id in ordered_ids:
            rec = records_by_id.get(run_id)
            if rec is None:
                continue
            metrics = rec["metrics"]
            judge = rec["judge_response"]
            totals = rec["usage_totals"]
            writer.writerow(
                [
                    rec["id"],
                    rec["text"],
                    rec["noise"],
                    f"{float(rec['level']):.1f}",
                    f"{float(metrics['cosine_sim']):.6f}",
                    f"{float(metrics['levenshtein_sim']):.6f}",
                    int(judge["score"]),
                    bool(judge["meaning_preserved"]),
                    _csv_val(totals["input_tokens"]),
                    _csv_val(totals["output_tokens"]),
                    _csv_val(totals["cost_usd"]),
                    f"{float(rec['seconds']):.3f}",
                ]
            )
    os.replace(tmp_path, csv_path)


def save_record_incremental(
    record: dict[str, Any],
    records_by_id: dict[str, dict[str, Any]],
    jsonl_path: pathlib.Path,
    csv_path: pathlib.Path,
    ordered_ids: list[str],
    io_lock: threading.Lock,
) -> None:
    with io_lock:
        jsonl_path.parent.mkdir(parents=True, exist_ok=True)
        with jsonl_path.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(record, ensure_ascii=False) + "\n")
            fh.flush()
        records_by_id[record["id"]] = record
        write_csv_atomic(records_by_id, csv_path, ordered_ids)
