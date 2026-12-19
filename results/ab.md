# Step 11 — Paired A/B Evaluation: Version A vs. Version B

## 1. Experimental Design & Statistical Test Setup

- **Paired observations:** `n = 20` exact pairs matched by `(text, noise, level)` across `t1`–`t4` and 5 noise conditions (`none@0.0`, `char@0.2`, `char@0.4`, `word@0.2`, `word@0.4`), fixed noise seed `42`.
- **Fixed controls:** Translator model `gemini-4-hydrogen-medium`, independent blind judge `gemini-4-neon-high`, embedding model `paraphrase-multilingual-MiniLM-L12-v2`, identical judge prompt (`versions/judge.md`) and 0–5 rubric.
- **Independent variable:** Translator prompt only — Version A (minimal) vs. Version B (`ROLE / TASK / FORMAT` with silent identification and verification of names, numbers, dates, and negations, and prohibition against inventing or reconstructing missing facts).
- **Hypothesis test:** One-sided paired sign-flip permutation test (`10,000` random sign flips, `seed = 0`), significance threshold $\alpha = 0.05$.
  - **Null hypothesis ($H_0$):** Version B is not better than Version A ($\mu_{B - A} \le 0$).
  - **Alternative hypothesis ($H_1$):** Version B improves on Version A ($\mu_{B - A} > 0$).
  - **P-value formula:** `(count(perm_mean >= obs_mean) + 1) / (10,000 + 1)` (exact Monte Carlo conservative estimate; raw `count / 10,000` also reported).
  - **Paired standardized effect size ($d_z$):** `mean(B - A) / sample_std(B - A, ddof=1)` with explicit zero-variance handling.
- **Cost metadata limitation:** Antigravity CLI reports per-call token usage and durations but not USD pricing, so `cost_usd` remains `null` in both `results/A.csv` and `results/B.csv`.
- **Visualization:** `results/ab-comparison.png`.

---

## 2. Primary A/B Statistical Results (`n = 20` Pairs)

| Metric | Mean A | Mean B | Mean Diff (B − A) | SD of Diffs | Paired Effect Size ($d_z$) | One-Sided p-value (`(k+1)/(N+1)`) | Raw `k/10000` | B > A / Tie / A > B | Significant ($\alpha=0.05$) |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **`judge_score` (0–5)** | 3.4000 | 3.3500 | -0.0500 | 0.2236 | -0.2236 | 1.0000 | 1.0000 | 0 / 19 / 1 | No |
| **`cosine_sim` (0–1)** | 0.7768 | 0.7675 | -0.0092 | 0.0199 | -0.4639 | 0.9789 | 0.9789 | 7 / 0 / 13 | No |
| `levenshtein_sim` *(supplementary)* | 0.7247 | 0.7135 | -0.0112 | 0.0339 | -0.3311 | 0.9208 | 0.9208 | 8 / 0 / 12 | No |

---

## 3. Statistical Conclusions & Interpretation

- **Judge Score (`judge_score`):** Statistically significant improvement was **not demonstrated** at $\alpha = 0.05$ (mean A = `3.4000`, mean B = `3.3500`, mean paired difference B − A = `-0.0500`, one-sided permutation $p = 1.0000 > 0.05$, paired $d_z = -0.2236$; B won 0, tied 19, A won 1). Because $p > 0.05$, we fail to reject $H_0$; this does **not** establish that Version B is worse than Version A.
- **Cosine Similarity (`cosine_sim`):** Statistically significant improvement was **not demonstrated** at $\alpha = 0.05$ (mean A = `0.7768`, mean B = `0.7675`, mean paired difference B − A = `-0.0092`, one-sided permutation $p = 0.9789 > 0.05$, paired $d_z = -0.4639$; B won 7, tied 0, A won 13). Because $p > 0.05$, we fail to reject $H_0$; this does **not** establish that Version B is worse than Version A.
- **Levenshtein Similarity (`levenshtein_sim`, supplementary):** Statistically significant improvement was **not demonstrated** at $\alpha = 0.05$ (mean A = `0.7247`, mean B = `0.7135`, mean paired difference B − A = `-0.0112`, one-sided permutation $p = 0.9208 > 0.05$, paired $d_z = -0.3311$; B won 8, tied 0, A won 12). Because $p > 0.05$, we fail to reject $H_0$; this does **not** establish that Version B is worse than Version A.

---

## 4. Breakdown by Noise Condition (Mean Across `t1`–`t4`)

| Noise | Level | Judge A | Judge B | Δ Judge (B−A) | Cosine A | Cosine B | Δ Cosine (B−A) | Meaning Preserved A | Meaning Preserved B |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| none | 0.0 | 5.00 | 5.00 | +0.00 | 0.9480 | 0.9499 | +0.0018 | 4/4 | 4/4 |
| char | 0.2 | 4.50 | 4.50 | +0.00 | 0.9476 | 0.9402 | -0.0074 | 4/4 | 4/4 |
| char | 0.4 | 4.00 | 3.75 | -0.25 | 0.9222 | 0.9165 | -0.0058 | 3/4 | 2/4 |
| word | 0.2 | 2.00 | 2.00 | +0.00 | 0.6415 | 0.6279 | -0.0137 | 0/4 | 0/4 |
| word | 0.4 | 1.50 | 1.50 | +0.00 | 0.4244 | 0.4034 | -0.0211 | 0/4 | 0/4 |

---

## 5. Breakdown by Text / Genre (Mean Across 5 Conditions)

| Text | Judge A | Judge B | Δ Judge (B−A) | Cosine A | Cosine B | Δ Cosine (B−A) |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| `t1` | 4.00 | 3.80 | -0.20 | 0.7994 | 0.7897 | -0.0097 |
| `t2` | 3.60 | 3.60 | +0.00 | 0.7232 | 0.7285 | +0.0053 |
| `t3` | 3.40 | 3.40 | +0.00 | 0.7563 | 0.7424 | -0.0139 |
| `t4` | 2.60 | 2.60 | +0.00 | 0.8282 | 0.8095 | -0.0187 |

---

## 6. All 20 Paired Observations

| ID | Judge A | Judge B | Δ Judge | Cosine A | Cosine B | Δ Cosine | Meaning A | Meaning B |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `t1__none__0.0` | 5 | 5 | +0 | 0.9636 | 0.9676 | +0.0040 | True | True |
| `t1__char__0.2` | 5 | 5 | +0 | 0.9700 | 0.9739 | +0.0039 | True | True |
| `t1__char__0.4` | 5 | 4 | -1 | 0.9764 | 0.9858 | +0.0094 | True | False |
| `t1__word__0.2` | 2 | 2 | +0 | 0.6103 | 0.5986 | -0.0117 | False | False |
| `t1__word__0.4` | 3 | 3 | +0 | 0.4767 | 0.4227 | -0.0540 | False | False |
| `t2__none__0.0` | 5 | 5 | +0 | 0.9680 | 0.9745 | +0.0065 | True | True |
| `t2__char__0.2` | 5 | 5 | +0 | 0.9583 | 0.9570 | -0.0013 | True | True |
| `t2__char__0.4` | 3 | 3 | +0 | 0.9655 | 0.9694 | +0.0039 | False | False |
| `t2__word__0.2` | 3 | 3 | +0 | 0.4979 | 0.5189 | +0.0210 | False | False |
| `t2__word__0.4` | 2 | 2 | +0 | 0.2262 | 0.2227 | -0.0035 | False | False |
| `t3__none__0.0` | 5 | 5 | +0 | 0.8696 | 0.8752 | +0.0055 | True | True |
| `t3__char__0.2` | 4 | 4 | +0 | 0.8871 | 0.8551 | -0.0320 | True | True |
| `t3__char__0.4` | 4 | 4 | +0 | 0.7685 | 0.7594 | -0.0091 | True | True |
| `t3__word__0.2` | 3 | 3 | +0 | 0.7509 | 0.7408 | -0.0102 | False | False |
| `t3__word__0.4` | 1 | 1 | +0 | 0.5053 | 0.4817 | -0.0236 | False | False |
| `t4__none__0.0` | 5 | 5 | +0 | 0.9909 | 0.9822 | -0.0087 | True | True |
| `t4__char__0.2` | 4 | 4 | +0 | 0.9748 | 0.9746 | -0.0002 | True | True |
| `t4__char__0.4` | 4 | 4 | +0 | 0.9785 | 0.9512 | -0.0273 | True | True |
| `t4__word__0.2` | 0 | 0 | +0 | 0.7070 | 0.6532 | -0.0539 | False | False |
| `t4__word__0.4` | 0 | 0 | +0 | 0.4896 | 0.4863 | -0.0033 | False | False |

---

## 7. Qualitative Discussion & Operational Trade-offs

1. **Baseline ceiling effect:** Version A already scored **`5/5`** (`meaning_preserved = True`) on all four clean texts (`none@0.0`), leaving zero upward headroom on `judge_score` for Version B on uncorrupted inputs (on `cosine_sim`, Version B edged up slightly on 3 of 4 clean texts: mean `0.9480` → `0.9499`, `+0.0018`).
2. **Near-identical judge outcomes (19/20 ties):** Across all 20 paired runs, Version A and Version B received the exact same judge score on **19 out of 20 pairs**. The sole divergence occurred on `t1__char__0.4` (`5/5` in A vs. `4/5` in B, even though `cosine_sim` was slightly higher in B: `0.9858` vs. `0.9764`), where Version B rendered `"equitable, rigorous higher education"` as `"tailored higher education"`, dropping the concepts of equity and rigor.
3. **Interaction between anti-reconstruction instructions and noisy inputs:** Version B explicitly instructs translators *"Do not invent information or silently reconstruct missing facts."* On uncorrupted texts this is benign, whereas under 20%–40% word/character corruption, refraining from aggressive contextual reconstruction cannot recover words already replaced by unrelated nouns (`narwhal`, `porcelain`, `gazebo`), so neither prompt can salvage `word@0.2` or `word@0.4` (`0/4` meaning preserved in both versions).
4. **Token overhead:** Version B's longer structured prompt and silent verification instructions increased cumulative token usage across the 80 calls from `256,804` input / `110,860` output tokens (Version A) to `260,192` input / `126,849` output tokens (Version B), without demonstrating a statistically significant gain in judge score or cosine similarity.
