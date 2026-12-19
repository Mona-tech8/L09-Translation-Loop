"""Generate two-panel noise robustness chart from BIU L09 experiment results."""

from __future__ import annotations

import argparse
import pathlib

import matplotlib.pyplot as plt
import pandas as pd

ROOT = pathlib.Path(__file__).resolve().parent


def compute_panel_means(df: pd.DataFrame, noise_type: str) -> pd.DataFrame:
    """Return mean metrics at 0%, 20%, and 40% for a given noise type."""
    rows = []
    for level in (0.0, 0.2, 0.4):
        if level == 0.0:
            sub = df[(df["noise"] == "none") & (df["level"] == 0.0)]
        else:
            sub = df[(df["noise"] == noise_type) & (df["level"] == level)]
        if len(sub) != 4:
            raise ValueError(
                f"Expected 4 rows for noise={noise_type}, level={level}, found {len(sub)}"
            )
        rows.append(
            {
                "pct": int(round(level * 100)),
                "cosine_sim": sub["cosine_sim"].mean(),
                "levenshtein_sim": sub["levenshtein_sim"].mean(),
                "judge_norm": (sub["judge_score"] / 5.0).mean(),
            }
        )
    return pd.DataFrame(rows)


def plot_noise_comparison(version: str = "A") -> pathlib.Path:
    csv_path = ROOT / "results" / f"{version}.csv"
    out_path = ROOT / "results" / f"noise-{version}.png"
    df = pd.read_csv(csv_path, na_values=["null"])

    if len(df) != 20 or df["id"].nunique() != 20:
        raise ValueError(f"Expected 20 unique rows in {csv_path}, got {len(df)} ({df['id'].nunique()} unique)")

    char_means = compute_panel_means(df, "char")
    word_means = compute_panel_means(df, "word")

    fig, axes = plt.subplots(1, 2, figsize=(12, 5.2), sharey=True)
    panels = [
        (axes[0], char_means, "Character Noise (Substitutions / Deletions / Swaps)"),
        (axes[1], word_means, "Word Noise (Unrelated Word Substitutions)"),
    ]

    series = [
        ("cosine_sim", "Mean Cosine Similarity (MiniLM)", "o", "#1f77b4", (0, 8)),
        ("levenshtein_sim", "Mean Levenshtein Similarity", "s", "#ff7f0e", (0, -14)),
        ("judge_norm", "Mean Judge Score / 5", "^", "#2ca02c", (16, 4)),
    ]

    for ax, data, title in panels:
        x = data["pct"]
        for col, label, marker, color, offset in series:
            y = data[col]
            ax.plot(x, y, marker=marker, linewidth=2.2, markersize=7, label=label, color=color)
            for xi, yi in zip(x, y):
                dx, dy = offset
                if col == "judge_norm" and xi == 40:
                    dx, dy = (-16, 5)
                if col == "cosine_sim" and xi == 0:
                    dx, dy = (14, -4)
                ax.annotate(
                    f"{yi:.2f}",
                    (xi, yi),
                    textcoords="offset points",
                    xytext=(dx, dy),
                    ha="center",
                    fontsize=8.5,
                    fontweight="semibold",
                    color=color,
                )
        ax.set_title(title, fontsize=11, fontweight="bold")
        ax.set_xlabel("Noise Level (%)", fontsize=10)
        ax.set_xticks([0, 20, 40])
        ax.set_xticklabels(["0%", "20%", "40%"])
        ax.set_xlim(-4, 45)
        ax.set_ylim(0.0, 1.08)
        ax.set_yticks([0.0, 0.2, 0.4, 0.6, 0.8, 1.0])
        ax.grid(True, linestyle="--", alpha=0.45)
        ax.legend(loc="lower left", fontsize=9, frameon=True)

    axes[0].set_ylabel("Normalized Score (0 to 1)", fontsize=10)
    fig.suptitle(
        f"BIU L09 — Translation Loop Robustness to Input Noise (Version {version}, Mean Across t1–t4)",
        fontsize=12.5,
        fontweight="bold",
        y=0.98,
    )
    fig.tight_layout(rect=(0, 0, 1, 0.94))
    out_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_path, dpi=180)
    plt.close(fig)
    return out_path


def main() -> int:
    parser = argparse.ArgumentParser(description="Plot L09 noise robustness results.")
    parser.add_argument("--version", choices=("A", "B"), default="A")
    args = parser.parse_args()
    out = plot_noise_comparison(args.version)
    print(f"Saved graph: {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
