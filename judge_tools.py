# /// script
# requires-python = ">=3.12"
# dependencies = [
#     "sentence-transformers",
#     "rapidfuzz",
# ]
# ///
"""Text similarity evaluation tools: Levenshtein and MiniLM cosine metrics."""

from __future__ import annotations

import argparse
import json
import pathlib
import sys
from typing import Any

from rapidfuzz.distance import Levenshtein
from sentence_transformers import SentenceTransformer

DEFAULT_MODEL = "paraphrase-multilingual-MiniLM-L12-v2"
_MODEL_CACHE: dict[str, SentenceTransformer] = {}


def load_model(model_name: str = DEFAULT_MODEL) -> SentenceTransformer:
    """Load and cache SentenceTransformer, preferring local HF cache when present."""
    if model_name not in _MODEL_CACHE:
        try:
            _MODEL_CACHE[model_name] = SentenceTransformer(
                model_name, local_files_only=True
            )
        except Exception:
            _MODEL_CACHE[model_name] = SentenceTransformer(model_name)
    return _MODEL_CACHE[model_name]


def levenshtein_similarity(text_a: str, text_b: str) -> float:
    """Return normalized Levenshtein similarity: 1 - edit_distance / max_len."""
    max_len = max(len(text_a), len(text_b))
    if max_len == 0:
        return 1.0
    edit_distance = Levenshtein.distance(text_a, text_b)
    return 1.0 - (edit_distance / max_len)


def cosine_metrics(
    text_a: str,
    text_b: str,
    model: SentenceTransformer | None = None,
    model_name: str = DEFAULT_MODEL,
) -> tuple[float, float]:
    """Return (cosine_similarity, cosine_distance) using normalized embeddings."""
    encoder = model if model is not None else load_model(model_name)
    embeddings = encoder.encode(
        [text_a, text_b],
        normalize_embeddings=True,
        show_progress_bar=False,
    )
    cos_sim = float(embeddings[0] @ embeddings[1])
    cos_dist = 1.0 - cos_sim
    return cos_sim, cos_dist


def evaluate_texts(
    text_a: str,
    text_b: str,
    model: SentenceTransformer | None = None,
    model_name: str = DEFAULT_MODEL,
) -> dict[str, Any]:
    """Compute Levenshtein similarity, cosine similarity, and cosine distance."""
    edit_distance = Levenshtein.distance(text_a, text_b)
    lev_sim = levenshtein_similarity(text_a, text_b)
    cos_sim, cos_dist = cosine_metrics(text_a, text_b, model=model, model_name=model_name)
    return {
        "model": model_name,
        "levenshtein_distance": edit_distance,
        "levenshtein_similarity": round(lev_sim, 6),
        "cosine_similarity": round(cos_sim, 6),
        "cosine_distance": round(cos_dist, 6),
    }


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Compute Levenshtein and MiniLM cosine metrics for two text files."
    )
    parser.add_argument("file_a", type=pathlib.Path, help="Path to first UTF-8 text file.")
    parser.add_argument("file_b", type=pathlib.Path, help="Path to second UTF-8 text file.")
    parser.add_argument(
        "--model",
        default=DEFAULT_MODEL,
        help=f"SentenceTransformer model name (default: {DEFAULT_MODEL}).",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    args = build_parser().parse_args(argv)
    text_a = args.file_a.read_text(encoding="utf-8").strip()
    text_b = args.file_b.read_text(encoding="utf-8").strip()
    result = {
        "file_a": str(args.file_a),
        "file_b": str(args.file_b),
        **evaluate_texts(text_a, text_b, model_name=args.model),
    }
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
