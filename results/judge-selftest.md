# Evaluation Tools Self-Test (`judge_tools.py`)

- **Script:** `judge_tools.py` (113 lines, with inline PEP 723 metadata for `sentence-transformers` and `rapidfuzz`)
- **Embedding model:** `paraphrase-multilingual-MiniLM-L12-v2` (normalized embeddings)
- **Metrics:**
  - Normalized Levenshtein similarity: `1 - edit_distance / max(len(a), len(b))`
  - Cosine similarity: dot product of L2-normalized embeddings
  - Cosine distance: `1 - cosine_similarity`

## Test Sentences

- **ORIG:** `Dr. Cohen did not approve the budget for 2025, because the report arrived late.`
- **R1:** `Dr. Cohen did not approve the 2025 budget because the report came late.`
- **R3:** `Dr. Kahn approved the budget for 2025, although the report arrived late.`

## Comparison Table

| Comparison | Levenshtein similarity | Cosine similarity | Cosine distance | Meaning preserved |
| :--- | :---: | :---: | :---: | :---: |
| ORIG vs R1 | 0.734177 | 0.983826 | 0.016174 | Yes |
| ORIG vs R3 | 0.759494 | 0.684516 | 0.315484 | No |

## Actual CLI JSON Outputs

### ORIG vs R1

```json
{
  "file_a": "selftest_orig.txt",
  "file_b": "selftest_r1.txt",
  "model": "paraphrase-multilingual-MiniLM-L12-v2",
  "levenshtein_distance": 21,
  "levenshtein_similarity": 0.734177,
  "cosine_similarity": 0.983826,
  "cosine_distance": 0.016174
}
```

### ORIG vs R3

```json
{
  "file_a": "selftest_orig.txt",
  "file_b": "selftest_r3.txt",
  "model": "paraphrase-multilingual-MiniLM-L12-v2",
  "levenshtein_distance": 19,
  "levenshtein_similarity": 0.759494,
  "cosine_similarity": 0.684516,
  "cosine_distance": 0.315484
}
```

## Why Character-Level Similarity Can Favor a Semantically Incorrect Sentence

In this self-test, normalized Levenshtein similarity ranked the semantically **wrong** sentence **R3** higher (`0.759494`, edit distance 19) than the faithful paraphrase **R1** (`0.734177`, edit distance 21).

1. **Equal weight per character, zero semantic weight:** Edit distance treats every character insertion, deletion, or substitution identically, regardless of how much meaning it carries.
2. **Negation flips cost very few characters:** Dropping `"did not "` and adding `"d"` (`did not approve` → `approved`) costs only a handful of character edits, yet it completely inverts the truth value of the sentence (from rejecting to approving the budget).
3. **Personal name substitutions are cheap in edit distance:** Replacing `"Cohen"` with `"Kahn"` changes only 3 characters, even though it attributes the action to a completely different person.
4. **Logical connectives vs. harmless paraphrasing:** Changing `"because"` to `"although"` flips causation into concession in just 7 edits while leaving `"the budget for 2025,"` and `"the report arrived late."` character-for-character intact. By contrast, **R1**'s harmless surface rephrasing (`"the budget for 2025,"` → `"the 2025 budget"`, `"arrived"` → `"came"`) changes word order and surface characters, incurring a larger edit distance (21 vs. 19) despite preserving 100% of the original meaning.

Sentence embeddings (`paraphrase-multilingual-MiniLM-L12-v2`) avoid this failure mode: **ORIG vs R1** achieves a cosine similarity of **`0.983826`** (distance `0.016174`), whereas **ORIG vs R3** drops sharply to **`0.684516`** (distance `0.315484`)—nearly a 20× larger cosine distance. Notice also that R3's cosine similarity remains moderately positive (`0.684516`) because both sentences share domain vocabulary (`Dr.`, `budget`, `2025`, `report`, `arrived late`), illustrating why combining embedding distance with explicit entity, numeric, and negation checks is valuable in rigorous AI evaluations.
