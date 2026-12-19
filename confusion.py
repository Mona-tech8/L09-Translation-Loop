"""Compute confusion matrices and evaluation metrics for Step 10."""

from __future__ import annotations

import json
import pathlib
import sys
from typing import Any

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

ROOT = pathlib.Path(__file__).resolve().parent
COSINE_THRESHOLD = 0.85


def compute_metrics(y_true: list[bool], y_pred: list[bool]) -> dict[str, Any]:
    tp = sum(t and p for t, p in zip(y_true, y_pred))
    fp = sum((not t) and p for t, p in zip(y_true, y_pred))
    tn = sum((not t) and (not p) for t, p in zip(y_true, y_pred))
    fn = sum(t and (not p) for t, p in zip(y_true, y_pred))
    total = tp + fp + tn + fn
    accuracy = (tp + tn) / total if total else 0.0
    precision = tp / (tp + fp) if (tp + fp) else 0.0
    recall = tp / (tp + fn) if (tp + fn) else 0.0
    return {
        "TP": tp,
        "FP": fp,
        "TN": tn,
        "FN": fn,
        "accuracy": accuracy,
        "precision": precision,
        "recall": recall,
    }


def plot_confusion_matrices(
    judge_m: dict[str, Any],
    cos_m: dict[str, Any],
    out_path: pathlib.Path,
) -> None:
    fig, axes = plt.subplots(1, 2, figsize=(11, 4.8))
    panels = [
        (axes[0], judge_m, "Independent Judge (meaning_preserved)"),
        (axes[1], cos_m, f"Cosine Similarity (threshold >= {COSINE_THRESHOLD:.2f})"),
    ]
    cell_tags = [["TP", "FN"], ["FP", "TN"]]

    for ax, m, title in panels:
        mat = np.array([[m["TP"], m["FN"]], [m["FP"], m["TN"]]])
        ax.imshow(mat, cmap="Blues", vmin=0, vmax=max(7, int(mat.max())))
        for r in range(2):
            for c in range(2):
                val = int(mat[r, c])
                color = "white" if val >= 4 else "#111111"
                ax.text(
                    c,
                    r,
                    f"{cell_tags[r][c]}\n{val}",
                    ha="center",
                    va="center",
                    fontsize=13,
                    fontweight="bold",
                    color=color,
                )
        ax.set_xticks([0, 1])
        ax.set_xticklabels(["Predicted: Yes", "Predicted: No"], fontsize=10)
        ax.set_yticks([0, 1])
        ax.set_yticklabels(["Reference: Yes", "Reference: No"], fontsize=10)
        ax.set_title(
            f"{title}\nAcc={m['accuracy']:.3f} | Prec={m['precision']:.3f} | Rec={m['recall']:.3f}",
            fontsize=10.5,
            fontweight="bold",
            pad=10,
        )

    fig.suptitle(
        "BIU L09 Step 10 — Confusion Matrices vs. AI-Assisted Reference Labels (n = 10)",
        fontsize=12.5,
        fontweight="bold",
        y=0.98,
    )
    fig.tight_layout(rect=(0, 0, 1, 0.92))
    out_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_path, dpi=180)
    plt.close(fig)


def write_markdown_report(
    merged: pd.DataFrame,
    judge_m: dict[str, Any],
    cos_m: dict[str, Any],
    logs_by_id: dict[str, dict[str, Any]],
    out_path: pathlib.Path,
) -> None:
    lines: list[str] = [
        "# Step 10 — Confusion Matrix & Agreement Analysis",
        "",
        "## Provenance & Methodological Limitation",
        "",
        "> **Important disclosure:** The reference labels recorded in `results/human.csv` (`human_kept`) were **proposed with AI assistance** and are **not** independently generated human judgments.",
        "",
        "### Why This Limitation Matters",
        "",
        "- **Non-independence / shared-prior bias:** Because the reference labels were AI-assisted rather than produced by independent human annotators, they may share similar evaluation heuristics with the LLM judge (`gemini-4-neon-high`). Consequently, high agreement between the reference labels and the independent judge (here 100%) cannot be treated as independent human validation and likely overstates real-world human–judge concordance.",
        "- **Borderline sensitivity:** Borderline cases where meaning is mostly preserved while proper names are corrupted (e.g., Case 6 `t2__char__0.4` vs. Case 7 `t3__char__0.4`) can shift human labeling decisions depending on the rater's strictness. True human evaluation with multiple blind raters and inter-annotator agreement (e.g., Cohen's kappa) would be required for rigorous validation.",
        "- **Small sample size (`n = 10`):** With 10 sampled cases (`seed = 1`: 3 positive, 7 negative), a single classification flip changes accuracy by 10 percentage points and precision/recall by ~33 percentage points.",
        "",
        "---",
        "",
        "## Evaluation Metrics Summary (n = 10)",
        "",
        "| Method | Decision Rule | TP | FP | TN | FN | Accuracy | Precision | Recall |",
        "| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |",
        (
            f"| Independent Judge (`gemini-4-neon-high`) | `meaning_preserved == True` | "
            f"{judge_m['TP']} | {judge_m['FP']} | {judge_m['TN']} | {judge_m['FN']} | "
            f"{judge_m['accuracy']:.4f} | {judge_m['precision']:.4f} | {judge_m['recall']:.4f} |"
        ),
        (
            f"| Cosine Similarity (`MiniLM`) | `cosine_sim >= {COSINE_THRESHOLD:.2f}` | "
            f"{cos_m['TP']} | {cos_m['FP']} | {cos_m['TN']} | {cos_m['FN']} | "
            f"{cos_m['accuracy']:.4f} | {cos_m['precision']:.4f} | {cos_m['recall']:.4f} |"
        ),
        "",
        "---",
        "",
        "## Confusion Matrices",
        "",
        "### 1. Independent Judge (`meaning_preserved`) vs. Reference Labels",
        "",
        "| | Predicted: Yes | Predicted: No |",
        "| :--- | :---: | :---: |",
        f"| **Reference: Yes** | **TP = {judge_m['TP']}** | **FN = {judge_m['FN']}** |",
        f"| **Reference: No** | **FP = {judge_m['FP']}** | **TN = {judge_m['TN']}** |",
        "",
        f"### 2. Cosine Similarity (`>= {COSINE_THRESHOLD:.2f}`) vs. Reference Labels",
        "",
        "| | Predicted: Yes | Predicted: No |",
        "| :--- | :---: | :---: |",
        f"| **Reference: Yes** | **TP = {cos_m['TP']}** | **FN = {cos_m['FN']}** |",
        f"| **Reference: No** | **FP = {cos_m['FP']}** | **TN = {cos_m['TN']}** |",
        "",
        "Visualization saved to `results/confusion.png`.",
        "",
        "---",
        "",
        "## Case-by-Case Comparison (10 Sampled Cases, Seed = 1)",
        "",
        "| # | ID | Noise | Level | Reference (`human_kept`) | Judge (`meaning_preserved`, score) | Cosine Sim | Cosine `>= 0.85` | Judge Outcome | Cosine Outcome |",
        "| :---: | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |",
    ]

    fp_cos_ids: list[str] = []
    fn_cos_ids: list[str] = []
    for idx, row in enumerate(merged.itertuples(index=False), 1):
        ref = bool(row.ref_bool)
        j_pred = bool(row.judge_bool)
        c_pred = bool(row.cos_bool)
        j_out = "TP" if (ref and j_pred) else "TN" if ((not ref) and (not j_pred)) else ("FP" if j_pred else "FN")
        c_out = "TP" if (ref and c_pred) else "TN" if ((not ref) and (not c_pred)) else ("FP" if c_pred else "FN")
        if c_out == "FP":
            fp_cos_ids.append(row.id)
        if c_out == "FN":
            fn_cos_ids.append(row.id)
        lines.append(
            f"| {idx} | `{row.id}` | {row.noise} | {row.level:.1f} | "
            f"{row.human_kept} | {'yes' if j_pred else 'no'} ({int(row.judge_score)}/5) | "
            f"{row.cosine_sim:.6f} | {'yes' if c_pred else 'no'} | {j_out} | {c_out} |"
        )

    lines.extend(["", "---", "", "## False Positives & Error Analysis (Actual Results)", ""])
    lines.append("### Independent Judge False Positives")
    lines.append(f"- **Count:** `{judge_m['FP']}` (no false positives or false negatives against the AI-assisted reference labels on these 10 cases; see provenance caveat above).")
    lines.append("")
    lines.append(f"### Cosine Similarity (`>= {COSINE_THRESHOLD:.2f}`) False Positives")
    for cid in fp_cos_ids:
        rec = logs_by_id[cid]
        lines.extend(
            [
                f"- **`{cid}`** (`cosine_sim = {rec['metrics']['cosine_sim']:.6f}` ≥ `0.85`, reference = `no`, judge `meaning_preserved = False`, `score = {rec['judge_response']['score']}/5`):",
                "  - **Why cosine produced a false positive:** Under 40% character noise on the news article (`t2`), the translator reconstructed almost all topic vocabulary and sentence structure, keeping the MiniLM sentence embedding extremely close to the original (`0.965496`).",
                f"  - **What actually broke in the text:** {rec['judge_response']['reason']}",
                "  - **Takeaway:** Dense sentence embeddings are dominated by global topic and lexical overlap; targeted entity corruptions (`Sarah Miller` → `Ida Miller`) and stakeholder shifts (`educators and parents` → `students and parents`) barely move the vector, causing thresholded cosine similarity to approve a factually corrupted back-translation.",
            ]
        )

    if fn_cos_ids:
        lines.extend(["", f"### Notable Cosine Similarity False Negative (`< {COSINE_THRESHOLD:.2f}`)"])
        for cid in fn_cos_ids:
            rec = logs_by_id[cid]
            lines.extend(
                [
                    f"- **`{cid}`** (`cosine_sim = {rec['metrics']['cosine_sim']:.6f}` < `0.85`, reference = `yes`, judge `meaning_preserved = True`, `score = {rec['judge_response']['score']}/5`):",
                    f"  - **Explanation:** {rec['judge_response']['reason']} Because informal idioms were paraphrased across hops (`saved my bacon` → `saved me`, `on the fence` → `torn`, `hits the nail on the head` → `spot on`) and speaker labels were corrupted (`Ma`, `Lima`, `Maik`, `Piz`), the embedding similarity dropped below `0.85` even though the conversational meaning remained intact.",
                ]
            )

    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")

    human_df = pd.read_csv(ROOT / "results" / "human.csv")
    a_df = pd.read_csv(ROOT / "results" / "A.csv", na_values=["null"])
    logs_by_id = {
        rec["id"]: rec
        for rec in (
            json.loads(line)
            for line in (ROOT / "runs" / "log-A.jsonl").read_text(encoding="utf-8").splitlines()
            if line.strip()
        )
    }

    if len(human_df) != 10 or human_df["human_kept"].isna().any():
        raise ValueError("results/human.csv must contain 10 labeled rows.")

    merged = human_df.merge(a_df, on="id", how="inner", validate="one_to_one")
    if len(merged) != 10:
        raise ValueError(f"Expected 10 matched rows, got {len(merged)}")

    merged["ref_bool"] = merged["human_kept"].astype(str).str.strip().str.lower().map({"yes": True, "no": False})
    if merged["ref_bool"].isna().any():
        raise ValueError("human_kept must contain only 'yes' or 'no'.")
    merged["judge_bool"] = merged["meaning_preserved"].astype(bool)
    merged["cos_bool"] = merged["cosine_sim"].astype(float) >= COSINE_THRESHOLD

    y_true = merged["ref_bool"].tolist()
    judge_m = compute_metrics(y_true, merged["judge_bool"].tolist())
    cos_m = compute_metrics(y_true, merged["cos_bool"].tolist())

    png_path = ROOT / "results" / "confusion.png"
    md_path = ROOT / "results" / "confusion.md"
    plot_confusion_matrices(judge_m, cos_m, png_path)
    write_markdown_report(merged, judge_m, cos_m, logs_by_id, md_path)

    print("=== STEP 10 CONFUSION MATRICES & METRICS (n=10, AI-assisted reference labels) ===")
    for name, m in [
        ("Independent Judge (meaning_preserved)", judge_m),
        (f"Cosine Similarity (>= {COSINE_THRESHOLD:.2f})", cos_m),
    ]:
        print(f"\n{name}:")
        print(f"  TP={m['TP']}  FN={m['FN']}")
        print(f"  FP={m['FP']}  TN={m['TN']}")
        print(
            f"  Accuracy={m['accuracy']:.4f}  Precision={m['precision']:.4f}  Recall={m['recall']:.4f}"
        )
    print(f"\nSaved: {md_path}")
    print(f"Saved: {png_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
