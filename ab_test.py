"""Paired A/B statistical comparison (Version A vs. Version B) for BIU L09."""

from __future__ import annotations

import math
import pathlib
import sys
from typing import Any

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

ROOT = pathlib.Path(__file__).resolve().parent
N_PERMUTATIONS = 10_000
PERM_SEED = 0
ALPHA = 0.05
CONDITION_ORDER = [
    ("none", 0.0, "None\n0%"),
    ("char", 0.2, "Char\n20%"),
    ("char", 0.4, "Char\n40%"),
    ("word", 0.2, "Word\n20%"),
    ("word", 0.4, "Word\n40%"),
]


def paired_permutation_analysis(
    values_a: np.ndarray,
    values_b: np.ndarray,
    n_perm: int = N_PERMUTATIONS,
    seed: int = PERM_SEED,
) -> dict[str, Any]:
    """Run one-sided paired sign-flip permutation test (H0: B is not better than A)."""
    diffs = values_b - values_a
    n = len(diffs)
    mean_a = float(np.mean(values_a))
    mean_b = float(np.mean(values_b))
    obs_diff = float(np.mean(diffs))
    std_diff = float(np.std(diffs, ddof=1)) if n > 1 else 0.0

    # Explicit zero-variance handling
    zero_variance = bool(np.isclose(std_diff, 0.0, atol=1e-15))
    if zero_variance:
        if np.isclose(obs_diff, 0.0, atol=1e-15):
            effect_size: float | None = 0.0
            effect_note = "zero variance (all paired differences are 0)"
        else:
            effect_size = None
            effect_note = "undefined (zero variance with non-zero constant difference)"
    else:
        effect_size = obs_diff / std_diff
        effect_note = "standard paired Cohen's d_z"

    rng = np.random.default_rng(seed)
    signs = rng.choice(np.array([-1.0, 1.0]), size=(n_perm, n))
    perm_means = (signs * diffs[None, :]).mean(axis=1)
    exceed_count = int(np.sum(perm_means >= obs_diff - 1e-15))
    p_value = (exceed_count + 1) / (n_perm + 1)
    p_raw = exceed_count / n_perm

    return {
        "n": n,
        "mean_a": mean_a,
        "mean_b": mean_b,
        "mean_diff": obs_diff,
        "std_diff": std_diff,
        "zero_variance": zero_variance,
        "effect_size": effect_size,
        "effect_note": effect_note,
        "exceed_count": exceed_count,
        "p_value": p_value,
        "p_raw": p_raw,
        "significant": p_value <= ALPHA,
        "wins_b": int(np.sum(diffs > 1e-12)),
        "ties": int(np.sum(np.isclose(diffs, 0.0, atol=1e-12))),
        "wins_a": int(np.sum(diffs < -1e-12)),
    }


def format_effect(res: dict[str, Any]) -> str:
    if res["effect_size"] is None or not math.isfinite(res["effect_size"]):
        return f"N/A ({res['effect_note']})"
    if res["zero_variance"]:
        return f"{res['effect_size']:.4f} (zero variance)"
    return f"{res['effect_size']:+.4f}"


def plot_ab_comparison(
    paired: pd.DataFrame,
    judge_res: dict[str, Any],
    cos_res: dict[str, Any],
    out_path: pathlib.Path,
) -> None:
    labels = [lbl for _, _, lbl in CONDITION_ORDER]
    x = np.arange(len(CONDITION_ORDER))
    width = 0.36

    fig, axes = plt.subplots(1, 2, figsize=(12.5, 5.2), sharey=True)
    panel_specs = [
        (
            axes[0],
            "judge_score_A",
            "judge_score_B",
            5.0,
            f"Mean Judge Score / 5\n(Overall A={judge_res['mean_a']/5:.3f}, B={judge_res['mean_b']/5:.3f}, "
            f"Δ={judge_res['mean_diff']/5:+.3f}, p={judge_res['p_value']:.4f})",
        ),
        (
            axes[1],
            "cosine_sim_A",
            "cosine_sim_B",
            1.0,
            f"Mean Cosine Similarity (MiniLM)\n(Overall A={cos_res['mean_a']:.3f}, B={cos_res['mean_b']:.3f}, "
            f"Δ={cos_res['mean_diff']:+.3f}, p={cos_res['p_value']:.4f})",
        ),
    ]

    for ax, col_a, col_b, denom, title in panel_specs:
        means_a, means_b = [], []
        for noise_t, lvl, _ in CONDITION_ORDER:
            sub = paired[(paired["noise"] == noise_t) & (paired["level"] == lvl)]
            means_a.append(float(sub[col_a].mean()) / denom)
            means_b.append(float(sub[col_b].mean()) / denom)

        bars_a = ax.bar(x - width / 2, means_a, width, label="Version A (Minimal)", color="#4c78a8", alpha=0.9)
        bars_b = ax.bar(x + width / 2, means_b, width, label="Version B (Structured)", color="#f58518", alpha=0.9)

        for bars in (bars_a, bars_b):
            for bar in bars:
                h = bar.get_height()
                ax.annotate(
                    f"{h:.2f}",
                    (bar.get_x() + bar.get_width() / 2, h),
                    textcoords="offset points",
                    xytext=(0, 4),
                    ha="center",
                    fontsize=8.5,
                    fontweight="bold",
                )

        ax.set_title(title, fontsize=10.5, fontweight="bold")
        ax.set_xticks(x)
        ax.set_xticklabels(labels, fontsize=9.5)
        ax.set_ylim(0.0, 1.12)
        ax.set_yticks([0.0, 0.2, 0.4, 0.6, 0.8, 1.0])
        ax.grid(True, axis="y", linestyle="--", alpha=0.45)
        ax.legend(loc="upper right", fontsize=9, frameon=True)

    axes[0].set_ylabel("Normalized Score (0 to 1)", fontsize=10)
    fig.suptitle(
        "BIU L09 Step 11 — Version A vs. Version B Paired Comparison (Mean Across t1–t4)",
        fontsize=12.5,
        fontweight="bold",
        y=0.98,
    )
    fig.tight_layout(rect=(0, 0, 1, 0.93))
    out_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_path, dpi=180)
    plt.close(fig)


def interpret_metric(name: str, res: dict[str, Any]) -> str:
    if res["significant"]:
        return (
            f"**{name}:** Statistically significant improvement demonstrated at $\\alpha = {ALPHA}$ "
            f"(mean A = `{res['mean_a']:.4f}`, mean B = `{res['mean_b']:.4f}`, "
            f"mean paired difference B − A = `{res['mean_diff']:+.4f}`, "
            f"one-sided permutation $p = {res['p_value']:.4f} \\le {ALPHA}$, "
            f"paired $d_z = {format_effect(res)}$; B won {res['wins_b']}, tied {res['ties']}, A won {res['wins_a']})."
        )
    return (
        f"**{name}:** Statistically significant improvement was **not demonstrated** at $\\alpha = {ALPHA}$ "
        f"(mean A = `{res['mean_a']:.4f}`, mean B = `{res['mean_b']:.4f}`, "
        f"mean paired difference B − A = `{res['mean_diff']:+.4f}`, "
        f"one-sided permutation $p = {res['p_value']:.4f} > {ALPHA}$, "
        f"paired $d_z = {format_effect(res)}$; B won {res['wins_b']}, tied {res['ties']}, A won {res['wins_a']}). "
        f"Because $p > {ALPHA}$, we fail to reject $H_0$; this does **not** establish that Version B is worse than Version A."
    )


def write_ab_markdown(
    paired: pd.DataFrame,
    judge_res: dict[str, Any],
    cos_res: dict[str, Any],
    lev_res: dict[str, Any],
    out_path: pathlib.Path,
) -> None:
    lines: list[str] = [
        "# Step 11 — Paired A/B Evaluation: Version A vs. Version B",
        "",
        "## 1. Experimental Design & Statistical Test Setup",
        "",
        "- **Paired observations:** `n = 20` exact pairs matched by `(text, noise, level)` across `t1`–`t4` and 5 noise conditions (`none@0.0`, `char@0.2`, `char@0.4`, `word@0.2`, `word@0.4`), fixed noise seed `42`.",
        "- **Fixed controls:** Translator model `gemini-4-hydrogen-medium`, independent blind judge `gemini-4-neon-high`, embedding model `paraphrase-multilingual-MiniLM-L12-v2`, identical judge prompt (`versions/judge.md`) and 0–5 rubric.",
        "- **Independent variable:** Translator prompt only — Version A (minimal) vs. Version B (`ROLE / TASK / FORMAT` with silent identification and verification of names, numbers, dates, and negations, and prohibition against inventing or reconstructing missing facts).",
        f"- **Hypothesis test:** One-sided paired sign-flip permutation test (`{N_PERMUTATIONS:,}` random sign flips, `seed = {PERM_SEED}`), significance threshold $\\alpha = {ALPHA}$.",
        "  - **Null hypothesis ($H_0$):** Version B is not better than Version A ($\\mu_{B - A} \\le 0$).",
        "  - **Alternative hypothesis ($H_1$):** Version B improves on Version A ($\\mu_{B - A} > 0$).",
        "  - **P-value formula:** `(count(perm_mean >= obs_mean) + 1) / (10,000 + 1)` (exact Monte Carlo conservative estimate; raw `count / 10,000` also reported).",
        "  - **Paired standardized effect size ($d_z$):** `mean(B - A) / sample_std(B - A, ddof=1)` with explicit zero-variance handling.",
        "- **Cost metadata limitation:** Antigravity CLI reports per-call token usage and durations but not USD pricing, so `cost_usd` remains `null` in both `results/A.csv` and `results/B.csv`.",
        "- **Visualization:** `results/ab-comparison.png`.",
        "",
        "---",
        "",
        "## 2. Primary A/B Statistical Results (`n = 20` Pairs)",
        "",
        "| Metric | Mean A | Mean B | Mean Diff (B − A) | SD of Diffs | Paired Effect Size ($d_z$) | One-Sided p-value (`(k+1)/(N+1)`) | Raw `k/10000` | B > A / Tie / A > B | Significant ($\\alpha=0.05$) |",
        "| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |",
    ]
    for label, res in [
        ("**`judge_score` (0–5)**", judge_res),
        ("**`cosine_sim` (0–1)**", cos_res),
        ("`levenshtein_sim` *(supplementary)*", lev_res),
    ]:
        lines.append(
            f"| {label} | {res['mean_a']:.4f} | {res['mean_b']:.4f} | {res['mean_diff']:+.4f} | "
            f"{res['std_diff']:.4f} | {format_effect(res)} | {res['p_value']:.4f} | {res['p_raw']:.4f} | "
            f"{res['wins_b']} / {res['ties']} / {res['wins_a']} | {'Yes' if res['significant'] else 'No'} |"
        )

    lines.extend(
        [
            "",
            "---",
            "",
            "## 3. Statistical Conclusions & Interpretation",
            "",
            f"- {interpret_metric('Judge Score (`judge_score`)', judge_res)}",
            f"- {interpret_metric('Cosine Similarity (`cosine_sim`)', cos_res)}",
            f"- {interpret_metric('Levenshtein Similarity (`levenshtein_sim`, supplementary)', lev_res)}",
            "",
            "---",
            "",
            "## 4. Breakdown by Noise Condition (Mean Across `t1`–`t4`)",
            "",
            "| Noise | Level | Judge A | Judge B | Δ Judge (B−A) | Cosine A | Cosine B | Δ Cosine (B−A) | Meaning Preserved A | Meaning Preserved B |",
            "| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |",
        ]
    )
    for noise_t, lvl, _ in CONDITION_ORDER:
        sub = paired[(paired["noise"] == noise_t) & (paired["level"] == lvl)]
        ja, jb = sub["judge_score_A"].mean(), sub["judge_score_B"].mean()
        ca, cb = sub["cosine_sim_A"].mean(), sub["cosine_sim_B"].mean()
        ma = int(sub["meaning_preserved_A"].sum())
        mb = int(sub["meaning_preserved_B"].sum())
        lines.append(
            f"| {noise_t} | {lvl:.1f} | {ja:.2f} | {jb:.2f} | {jb - ja:+.2f} | "
            f"{ca:.4f} | {cb:.4f} | {cb - ca:+.4f} | {ma}/4 | {mb}/4 |"
        )

    lines.extend(
        [
            "",
            "---",
            "",
            "## 5. Breakdown by Text / Genre (Mean Across 5 Conditions)",
            "",
            "| Text | Judge A | Judge B | Δ Judge (B−A) | Cosine A | Cosine B | Δ Cosine (B−A) |",
            "| :--- | :---: | :---: | :---: | :---: | :---: | :---: |",
        ]
    )
    for tid in ("t1", "t2", "t3", "t4"):
        sub = paired[paired["text"] == tid]
        ja, jb = sub["judge_score_A"].mean(), sub["judge_score_B"].mean()
        ca, cb = sub["cosine_sim_A"].mean(), sub["cosine_sim_B"].mean()
        lines.append(
            f"| `{tid}` | {ja:.2f} | {jb:.2f} | {jb - ja:+.2f} | {ca:.4f} | {cb:.4f} | {cb - ca:+.4f} |"
        )

    lines.extend(
        [
            "",
            "---",
            "",
            "## 6. All 20 Paired Observations",
            "",
            "| ID | Judge A | Judge B | Δ Judge | Cosine A | Cosine B | Δ Cosine | Meaning A | Meaning B |",
            "| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |",
        ]
    )
    for r in paired.itertuples(index=False):
        lines.append(
            f"| `{r.id_A}` | {int(r.judge_score_A)} | {int(r.judge_score_B)} | "
            f"{int(r.judge_score_B) - int(r.judge_score_A):+d} | "
            f"{r.cosine_sim_A:.4f} | {r.cosine_sim_B:.4f} | {r.cosine_sim_B - r.cosine_sim_A:+.4f} | "
            f"{bool(r.meaning_preserved_A)} | {bool(r.meaning_preserved_B)} |"
        )

    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")

    df_a = pd.read_csv(ROOT / "results" / "A.csv", na_values=["null"])
    df_b = pd.read_csv(ROOT / "results" / "B.csv", na_values=["null"])

    if len(df_a) != 20 or df_a["id"].nunique() != 20:
        raise ValueError(f"Expected 20 unique rows in results/A.csv, found {len(df_a)}")
    if len(df_b) != 20 or df_b["id"].nunique() != 20:
        raise ValueError(f"Expected 20 unique rows in results/B.csv, found {len(df_b)}")

    paired = df_a.merge(
        df_b,
        on=["text", "noise", "level"],
        suffixes=("_A", "_B"),
        how="inner",
        validate="one_to_one",
    )
    if len(paired) != 20:
        raise ValueError(f"Expected 20 matched pairs, got {len(paired)}")

    judge_res = paired_permutation_analysis(
        paired["judge_score_A"].to_numpy(dtype=float),
        paired["judge_score_B"].to_numpy(dtype=float),
    )
    cos_res = paired_permutation_analysis(
        paired["cosine_sim_A"].to_numpy(dtype=float),
        paired["cosine_sim_B"].to_numpy(dtype=float),
    )
    lev_res = paired_permutation_analysis(
        paired["levenshtein_sim_A"].to_numpy(dtype=float),
        paired["levenshtein_sim_B"].to_numpy(dtype=float),
    )

    md_path = ROOT / "results" / "ab.md"
    png_path = ROOT / "results" / "ab-comparison.png"
    write_ab_markdown(paired, judge_res, cos_res, lev_res, md_path)
    plot_ab_comparison(paired, judge_res, cos_res, png_path)

    print("=== STEP 11 PAIRED A/B EVALUATION (n=20, 10,000 sign flips, seed=0, alpha=0.05) ===")
    for name, res in [
        ("judge_score", judge_res),
        ("cosine_sim", cos_res),
        ("levenshtein_sim", lev_res),
    ]:
        print(
            f"{name:16s} | Mean A={res['mean_a']:.4f} | Mean B={res['mean_b']:.4f} | "
            f"Diff(B-A)={res['mean_diff']:+.4f} | SD={res['std_diff']:.4f} | "
            f"d_z={format_effect(res)} | p={res['p_value']:.4f} (raw {res['p_raw']:.4f}) | "
            f"W/T/L={res['wins_b']}/{res['ties']}/{res['wins_a']} | sig={res['significant']}"
        )
    print(f"\nSaved: {md_path}")
    print(f"Saved: {png_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
