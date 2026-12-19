# Version A Noise Robustness Analysis

## 1. Experiment Configuration & Verification

- **Prompt version:** Version A (minimal translator prompts in `versions/A/translator-{fr,he,en}.md`)
- **Translation model (fixed across all 3 hops):** `gemini-4-hydrogen-medium`
- **Judge model (blind, fixed):** `gemini-4-neon-high`
- **Embedding model:** `paraphrase-multilingual-MiniLM-L12-v2`
- **Grid:** 4 texts (`t1`–`t4`) × 5 noise conditions (`none@0.0`, `char@0.2`, `char@0.4`, `word@0.2`, `word@0.4`), fixed seed `42`.
- **Integrity check:**
  - `results/A.csv`: **20 rows**, **20 unique IDs** (`id` column verified).
  - `runs/log-A.jsonl`: **20 records**, **20 unique IDs**, **80 unique Antigravity CLI `conversation_id`s** (60 translation hops + 20 blind judge evaluations; zero shared history across any hop or judge).
  - **Usage totals across all 80 calls:** `256,804` input tokens, `110,860` output tokens, `765.39s` cumulative loop time (4 parallel workers, ~3m 21s wall-clock for remaining 19 loops after the 1-loop smoke test).
  - **Cost metadata limitation:** Antigravity CLI (`agy --output-format json`) reports token counts and durations per call, but does **not** return USD cost (`cost_usd`) metadata. Accordingly, `cost_usd` is recorded as `null` in both `runs/log-A.jsonl` and `results/A.csv` rather than fabricated.
- **Generated chart:** `results/noise-A.png` (generated via `plot.py --version A`).

---

## 2. Aggregate Scores Across All Four Texts (`t1`–`t4`)

### By Noise Type and Level

| Noise Type | Noise Level | Mean Cosine Similarity | Mean Levenshtein Similarity | Mean Judge Score (0–5) | Mean Judge / 5 | Meaning Preserved Rate |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| `none` (baseline) | 0% | 0.9480 | 0.8164 | 5.00 | 1.00 | 100% (4/4) |
| `char` | 20% | 0.9476 | 0.8184 | 4.50 | 0.90 | 100% (4/4) |
| `char` | 40% | 0.9222 | 0.8054 | 4.00 | 0.80 | 75% (3/4) |
| `word` | 20% | 0.6415 | 0.6397 | 2.00 | 0.40 | 0% (0/4) |
| `word` | 40% | 0.4244 | 0.5436 | 1.50 | 0.30 | 0% (0/4) |
| **Overall (20 runs)** | — | **0.7768** | **0.7247** | **3.40** | **0.68** | **55% (11/20)** |

### By Text / Genre (Averaged Across All 5 Conditions)

| Text | Genre | Mean Cosine Similarity | Mean Levenshtein Similarity | Mean Judge Score (0–5) | Mean Judge / 5 | Meaning Preserved Rate |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: |
| `t1` | Academic abstract | 0.7994 | 0.7155 | 4.00 | 0.80 | 60% (3/5) |
| `t2` | Short news article | 0.7232 | 0.6923 | 3.60 | 0.72 | 40% (2/5) |
| `t3` | Informal dialogue (idioms) | 0.7563 | 0.6954 | 3.40 | 0.68 | 60% (3/5) |
| `t4` | Factual passage (names/numbers/dates/negation) | 0.8282 | 0.7956 | 2.60 | 0.52 | 60% (3/5) |

---

## 3. Which Noise Type Was More Damaging?

**Word-level noise was dramatically more damaging than character-level noise across every single metric and every single text.**

1. **Character noise (`20%` and `40%`) showed strong LLM denoising resilience:**
   - Moving from `0%` to `20%` character noise left mean cosine similarity virtually unchanged (`0.9480` → `0.9476`) and mean Levenshtein similarity essentially flat (`0.8164` → `0.8184`), while mean judge score dipped modestly from `5.00` (`1.00`) to `4.50` (`0.90`).
   - Even at `40%` character noise, `gemini-4-hydrogen-medium` reconstructed most scrambled English words from surrounding context during Hop 1 (`translator-fr`), keeping mean cosine similarity at `0.9222`, mean Levenshtein similarity at `0.8054`, and mean judge score at `4.00` (`0.80`), with `3/4` texts still judged `meaning_preserved=True`.
   - **What character noise DID break:** Low-redundancy proper names that cannot be inferred from context! At `20%`–`40%` character noise, `t3` lost speaker names (`Liam` → `Lia`; at `40%`, `Maya`/`Liam` → `Ma`/`Maik`/`Lima`/`Piz`), `t4` corrupted fictional researcher names (`Miriam Halvorsen` → `Miriam Halvdan` at `20%` and `Mireille Halvorsen` at `40%`; `Kenji Takahashi` → `Kaji Takahashi` at `20%`), and `t2` at `40%` corrupted `Sarah Miller` → `Ida Miller` and `educators and parents` → `students and parents`.
2. **Word noise (`20%` and `40%`) caused catastrophic semantic collapse:**
   - At `20%` word noise, `meaning_preserved` dropped to **`0%` (0/4)** across all four texts. Mean cosine similarity fell by `-0.3065` (`0.9480` → `0.6415`), mean Levenshtein similarity dropped by `-0.1767` (`0.8164` → `0.6397`), and mean judge score plunged by `-60%` (`5.00` → `2.00`, i.e., `1.00` → `0.40`).
   - At `40%` word noise, mean cosine similarity collapsed to **`0.4244`**, Levenshtein to **`0.5436`**, and judge score to **`1.50` (`0.30`)** with **`0/4`** preserving meaning.
   - **Why:** Unlike typos—which leave strong orthographic and contextual clues for the first translator to repair—unrelated English word substitutions (`narwhal`, `porcelain`, `gazebo`, `crocodile`, `saxophone`, `avalanche`) are syntactically well-formed words that Version A's minimal translator faithfully translates into French and Hebrew as literal objects, permanently injecting hallucinated content (`invented=True` on all 8 word-noise runs) and destroying names, dates, units, and negations (`t4__word__0.2` and `t4__word__0.4` both scored `0/5`).

---

## 4. Where the Metrics Disagree (Actual Observed Cases)

1. **High Cosine & Levenshtein vs. Judge Failure on Entity/Factual Corruption (`char` noise):**
   - **`t2__char__0.4`:** `cosine_sim = 0.9655`, `levenshtein_sim = 0.7619`, yet **`judge_score = 3/5` (`0.60`), `meaning_preserved = False`**. The embedding and surface overlap stayed very high because overall news structure and vocabulary remained intact, yet the blind judge caught that `Sarah Miller` became `Ida Miller` and `educators and parents` shifted to `students and parents`.
   - **`t4__char__0.2` and `t4__char__0.4`:** Both achieved near-ceiling `cosine_sim` (`0.9748` and `0.9785`) and high `levenshtein_sim` (`0.8525` and `0.8765`), yet the judge deducted 1 point (`4/5`) on each because fictional researcher names were silently mutated (`Miriam Halvorsen` → `Miriam Halvdan` / `Mireille Halvorsen`, `Kenji Takahashi` → `Kaji Takahashi`).
2. **Surface Levenshtein Floor Exceeding Both Cosine Similarity and Judge Score (`word` noise at 40%):**
   - Across `word@0.4`, mean **Levenshtein similarity (`0.5436`) stayed noticeably higher than mean Cosine similarity (`0.4244`) and far above mean Judge/5 (`0.30`)**.
   - **`t2__word__0.4`:** `levenshtein_sim = 0.5112` is more than **2.2× higher** than `cosine_sim = 0.2262`, because the remaining ~60% uncorrupted scaffold words and punctuation keep half the character sequence aligned even after the news article turns into nonsensical prose (`BOSTON` → `Narwhal`, `Sarah Miller` → `Saxophone Miller`).
   - **`t4__word__0.2` and `t4__word__0.4`:** Both scored **`0/5` (`0.00`)** from the blind judge—failing *all five* criteria (meaning, names, dates/units, negations, and invented content)—yet retained high surface and moderate embedding scores (`t4__word__0.2`: `lev=0.7368`, `cos=0.7070`; `t4__word__0.4`: `lev=0.6238`, `cos=0.4896`). Notice that `t4` actually had the **highest** average cosine (`0.8282`) and Levenshtein (`0.7956`) across the four texts, yet the **lowest** average judge score (`2.60/5`, `0.52`), because its dense factual constraints (two fictional names, four numbers, an explicit date, and two negations) exposed failures that surface and embedding metrics largely glossed over.
3. **Lower Surface/Embedding Similarity Despite Perfect Judge Score on Idiomatic Paraphrase (`t3__none__0.0`):**
   - On clean informal dialogue (`t3__none__0.0`), the judge awarded a perfect **`5/5` (`1.00`)** because all idioms were paraphrased accurately into equivalent natural English with speaker names and polarity intact, while `cosine_sim` (`0.8696`) and `levenshtein_sim` (`0.7613`) were the lowest of all four clean baselines due to legitimate idiomatic rewording across French and Hebrew.
4. **Partial-Credit Disagreement Under Severe Word Noise (`t1__word__0.4` vs `t1__word__0.2`):**
   - `t1__word__0.4` scored `3/5` (`0.60`) while `t1__word__0.2` scored `2/5` (`0.40`) despite lower cosine (`0.4767` vs `0.6103`) and lower Levenshtein (`0.5117` vs `0.6026`). Inspection of `runs/log-A.jsonl` explains why: `t1` has no proper names in the original, and at `20%` word noise the back-translation happened to turn `"tangerine"` into capitalized `"Mandarin"` (tripping `names_ok=False`), whereas at `40%` no capitalized proper name was introduced (`names_ok=True`, while `meaning_preserved=False` and `invented=True` failed in both). This highlights an important property of additive 0–5 rubrics when a text lacks proper names, numbers, or negations to fail on.

---

## 5. Complete Version A Results Table (`results/A.csv`)

| ID | Text | Noise | Level | Cosine Sim | Levenshtein Sim | Judge Score | Meaning Preserved | Input Tokens | Output Tokens | Cost (USD) | Seconds |
| :--- | :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `t1__none__0.0` | t1 | none | 0.0 | 0.963627 | 0.819588 | 5 | True | 12900 | 4388 | null | 33.998 |
| `t1__char__0.2` | t1 | char | 0.2 | 0.969975 | 0.810952 | 5 | True | 13626 | 5108 | null | 36.118 |
| `t1__char__0.4` | t1 | char | 0.4 | 0.976430 | 0.832675 | 5 | True | 12782 | 5490 | null | 36.532 |
| `t1__word__0.2` | t1 | word | 0.2 | 0.610296 | 0.602579 | 2 | False | 12664 | 6183 | null | 42.720 |
| `t1__word__0.4` | t1 | word | 0.4 | 0.476733 | 0.511658 | 3 | False | 13111 | 7593 | null | 46.683 |
| `t2__none__0.0` | t2 | none | 0.0 | 0.967997 | 0.796388 | 5 | True | 12759 | 4788 | null | 36.476 |
| `t2__char__0.2` | t2 | char | 0.2 | 0.958304 | 0.789819 | 5 | True | 12855 | 4422 | null | 35.051 |
| `t2__char__0.4` | t2 | char | 0.4 | 0.965496 | 0.761905 | 3 | False | 12873 | 8011 | null | 50.638 |
| `t2__word__0.2` | t2 | word | 0.2 | 0.497921 | 0.602041 | 3 | False | 12807 | 5885 | null | 40.318 |
| `t2__word__0.4` | t2 | word | 0.4 | 0.226164 | 0.511177 | 2 | False | 12810 | 5787 | null | 37.166 |
| `t3__none__0.0` | t3 | none | 0.0 | 0.869640 | 0.761290 | 5 | True | 12759 | 4038 | null | 32.677 |
| `t3__char__0.2` | t3 | char | 0.2 | 0.887134 | 0.820202 | 4 | True | 12790 | 4843 | null | 36.745 |
| `t3__char__0.4` | t3 | char | 0.4 | 0.768530 | 0.750538 | 4 | True | 12588 | 6019 | null | 41.723 |
| `t3__word__0.2` | t3 | word | 0.2 | 0.750926 | 0.617241 | 3 | False | 12854 | 5174 | null | 34.619 |
| `t3__word__0.4` | t3 | word | 0.4 | 0.505279 | 0.527869 | 1 | False | 12873 | 5953 | null | 42.265 |
| `t4__none__0.0` | t4 | none | 0.0 | 0.990892 | 0.888508 | 5 | True | 12850 | 4466 | null | 31.761 |
| `t4__char__0.2` | t4 | char | 0.2 | 0.974806 | 0.852487 | 4 | True | 12913 | 5359 | null | 36.147 |
| `t4__char__0.4` | t4 | char | 0.4 | 0.978517 | 0.876501 | 4 | True | 12704 | 6466 | null | 39.895 |
| `t4__word__0.2` | t4 | word | 0.2 | 0.707023 | 0.736842 | 0 | False | 12888 | 5513 | null | 36.345 |
| `t4__word__0.4` | t4 | word | 0.4 | 0.489611 | 0.623779 | 0 | False | 12398 | 5374 | null | 37.511 |
