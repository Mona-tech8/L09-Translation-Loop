# Step 10 — Confusion Matrix & Agreement Analysis

## Provenance & Methodological Limitation

> **Important disclosure:** The reference labels recorded in `results/human.csv` (`human_kept`) were **proposed with AI assistance** and are **not** independently generated human judgments.

### Why This Limitation Matters

- **Non-independence / shared-prior bias:** Because the reference labels were AI-assisted rather than produced by independent human annotators, they may share similar evaluation heuristics with the LLM judge (`gemini-4-neon-high`). Consequently, high agreement between the reference labels and the independent judge (here 100%) cannot be treated as independent human validation and likely overstates real-world human–judge concordance.
- **Borderline sensitivity:** Borderline cases where meaning is mostly preserved while proper names are corrupted (e.g., Case 6 `t2__char__0.4` vs. Case 7 `t3__char__0.4`) can shift human labeling decisions depending on the rater's strictness. True human evaluation with multiple blind raters and inter-annotator agreement (e.g., Cohen's kappa) would be required for rigorous validation.
- **Small sample size (`n = 10`):** With 10 sampled cases (`seed = 1`: 3 positive, 7 negative), a single classification flip changes accuracy by 10 percentage points and precision/recall by ~33 percentage points.

---

## Evaluation Metrics Summary (n = 10)

| Method | Decision Rule | TP | FP | TN | FN | Accuracy | Precision | Recall |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| Independent Judge (`gemini-4-neon-high`) | `meaning_preserved == True` | 3 | 0 | 7 | 0 | 1.0000 | 1.0000 | 1.0000 |
| Cosine Similarity (`MiniLM`) | `cosine_sim >= 0.85` | 2 | 1 | 6 | 1 | 0.8000 | 0.6667 | 0.6667 |

---

## Confusion Matrices

### 1. Independent Judge (`meaning_preserved`) vs. Reference Labels

| | Predicted: Yes | Predicted: No |
| :--- | :---: | :---: |
| **Reference: Yes** | **TP = 3** | **FN = 0** |
| **Reference: No** | **FP = 0** | **TN = 7** |

### 2. Cosine Similarity (`>= 0.85`) vs. Reference Labels

| | Predicted: Yes | Predicted: No |
| :--- | :---: | :---: |
| **Reference: Yes** | **TP = 2** | **FN = 1** |
| **Reference: No** | **FP = 1** | **TN = 6** |

Visualization saved to `results/confusion.png`.

---

## Case-by-Case Comparison (10 Sampled Cases, Seed = 1)

| # | ID | Noise | Level | Reference (`human_kept`) | Judge (`meaning_preserved`, score) | Cosine Sim | Cosine `>= 0.85` | Judge Outcome | Cosine Outcome |
| :---: | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| 1 | `t1__word__0.4` | word | 0.4 | no | no (3/5) | 0.476733 | no | TN | TN |
| 2 | `t4__word__0.2` | word | 0.2 | no | no (0/5) | 0.707023 | no | TN | TN |
| 3 | `t1__char__0.4` | char | 0.4 | yes | yes (5/5) | 0.976430 | yes | TP | TP |
| 4 | `t2__word__0.2` | word | 0.2 | no | no (3/5) | 0.497921 | no | TN | TN |
| 5 | `t1__word__0.2` | word | 0.2 | no | no (2/5) | 0.610296 | no | TN | TN |
| 6 | `t2__char__0.4` | char | 0.4 | no | no (3/5) | 0.965496 | yes | TN | FP |
| 7 | `t3__char__0.4` | char | 0.4 | yes | yes (4/5) | 0.768530 | no | TP | FN |
| 8 | `t3__word__0.4` | word | 0.4 | no | no (1/5) | 0.505279 | no | TN | TN |
| 9 | `t3__word__0.2` | word | 0.2 | no | no (3/5) | 0.750926 | no | TN | TN |
| 10 | `t3__none__0.0` | none | 0.0 | yes | yes (5/5) | 0.869640 | yes | TP | TP |

---

## False Positives & Error Analysis (Actual Results)

### Independent Judge False Positives
- **Count:** `0` (no false positives or false negatives against the AI-assisted reference labels on these 10 cases; see provenance caveat above).

### Cosine Similarity (`>= 0.85`) False Positives
- **`t2__char__0.4`** (`cosine_sim = 0.965496` ≥ `0.85`, reference = `no`, judge `meaning_preserved = False`, `score = 3/5`):
  - **Why cosine produced a false positive:** Under 40% character noise on the news article (`t2`), the translator reconstructed almost all topic vocabulary and sentence structure, keeping the MiniLM sentence embedding extremely close to the original (`0.965496`).
  - **What actually broke in the text:** The personal name 'Sarah Miller' was corrupted to 'Ida Miller' (failing names_ok), and meaning was distorted by changing 'educators and parents' to 'students and parents', 'automated feedback' to 'instant feedback', and omitting 'Ministry' from 'Ministry officials' (failing meaning_preserved). Dates/time references and polarity were preserved, and no new claims or entities were invented.
  - **Takeaway:** Dense sentence embeddings are dominated by global topic and lexical overlap; targeted entity corruptions (`Sarah Miller` → `Ida Miller`) and stakeholder shifts (`educators and parents` → `students and parents`) barely move the vector, causing thresholded cosine similarity to approve a factually corrupted back-translation.

### Notable Cosine Similarity False Negative (`< 0.85`)
- **`t3__char__0.4`** (`cosine_sim = 0.768530` < `0.85`, reference = `yes`, judge `meaning_preserved = True`, `score = 4/5`):
  - **Explanation:** Core meaning, quantities ('half'), and negations ('no pain, no gain') are preserved without invented claims, but all speaker names are corrupted: 'Maya' becomes 'Ma' and 'Maik', and 'Liam' becomes 'Lima' and 'Piz'. Because informal idioms were paraphrased across hops (`saved my bacon` → `saved me`, `on the fence` → `torn`, `hits the nail on the head` → `spot on`) and speaker labels were corrupted (`Ma`, `Lima`, `Maik`, `Piz`), the embedding similarity dropped below `0.85` even though the conversational meaning remained intact.
