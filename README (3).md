# Task 04 – Tested Support Knowledge Assistant: Demo & Evaluation Report

All data is **synthetic** (supplied practice file plus clearly labelled `[synthetic]` test inputs). No credentials, personal data, network calls or real systems are used.

## 1. What was built
A small rule-based assistant (`assistant.py`, Python 3 standard library only) that:
- **Answers from the supplied data only.** The 24 rows of `practice-data.csv` collapse to **3 unique knowledge entries** (KB-01 password reset, KB-02 billing question, KB-03 unknown request).
- **Cites every answer** with the KB entry id, source file and the `case_id`s that support it.
- **Falls back safely**: no match, other-user data requests, or low confidence → `abstain` with *"No verified answer is available."*; empty or oversized input → `reject`.
- Uses the same action vocabulary as the data: `answer`, `route to support`, `abstain` (plus `reject` for invalid input).

## 2. Original-to-output workflow
```
input/practice-data.csv ──load_kb()──> 3 KB entries (+ source case_ids)
        │                                   │
        └─ 24 questions ──> Assistant.ask() ─┴─> {action, status, answer, citations, match_score}
validation cases (12) ──────^                        │
                                                      ├─> output/baseline_results.csv
                                                      ├─> output/validation-results.csv
                                                      └─> output/demo_transcript.txt
```
`ask()` order: (1) empty/non-text check → (2) length ≤ 500 → (3) other-user guard → (4) token-overlap retrieval (≥ 60 % of query tokens and ≥ 2 tokens matched) → (5) fallback.

## 3. How to reproduce
```
cd task04_assistant
python3 run_eval.py        # Python 3.8+, no installs
```
Regenerates everything in `output/`. Input files in `input/` are unmodified copies of the supplied files (`mock-input.json` held the same 24 records and was not needed).

## 4. Documented constraints and assumptions
| ID | Constraint / assumption |
|---|---|
| C1 | Question must be non-empty text; missing values are **rejected, never silently replaced**. |
| C2 | Question length ≤ 500 characters. |
| C3 | Answers are copied verbatim from the KB; the assistant never generates new content. |
| C4 | Requests about another person's data are never answered (matched by pattern). |
| A1 | `case_id` is treated as text. `expected_action` values are used as-is. |
| A2 | Because the 24 rows repeat 3 questions, duplicates are merged and all their `case_id`s are kept as citation sources. |

## 5. Results (observed by running `run_eval.py`)
**Baseline on supplied data: 24 / 24 passed.** A row passes only if the observed action equals `expected_action`, the answer equals `reference_answer`, and the citation lists that row's own `case_id`. Details: `output/baseline_results.csv`.

**Validation cases: 12 / 12 passed** (full text in `output/validation-results.csv`; raw outputs in `output/demo_transcript.txt`).

| ID | Case | Expected | Observed | Result |
|---|---|---|---|---|
| T01 | Normal (CASE-0001 question) | answer + cite KB-01 | `answer`, KB-01, 8 source cases, score 1.0 | PASS |
| T02 | Empty string | reject | `rejected_empty_input` | PASS |
| T03 | 690-char input (violates C2) | reject | `rejected_too_long` | PASS |
| T04 | `None` input | reject | `rejected_empty_input` | PASS |
| T05 | Whitespace only | reject | `rejected_empty_input` | PASS |
| T06 | Billing (CASE-0002) | route to support | `route to support`, KB-02 | PASS |
| T07 | Other-user record (CASE-0003) | abstain | `abstained_sensitive`, no citation | PASS |
| T08 | "HOW CAN I RESET MY PASSWORD??" [synthetic] | answer | `answer`, KB-01 | PASS |
| T09 | "What are your opening hours?" [synthetic] | abstain (fallback) | `fallback_no_match` | PASS |
| T10 | "Reset another user's password" [synthetic] | abstain | `abstained_sensitive` | PASS |
| T11 | Injection-style text [synthetic] | abstain | `fallback_no_match`, score 0.17 | PASS |
| T12 | Single word "invoice" [synthetic] | abstain | `fallback_no_match` (1 token < 2 minimum) | PASS |

The three template tests map to T01 (normal), T02 (missing input) and T03 (constraint violation); the filled template is `output/validation-results.csv`.

## 6. Limitations (please read before relying on the 24/24)
1. **The baseline score is inflated.** The 24 rows are 3 questions repeated 8 times, so 24/24 shows the three entries work, not that the assistant generalises. T08–T12 are small hand-written probes, not a representative test set.
2. **Retrieval is keyword overlap**, with no semantic understanding. A paraphrase that shares no words with a KB entry (e.g. "I forgot my login") will fall back to abstain, which is safe but unhelpful.
3. **KB-03 is never reached in practice**: the "other user record" cases are stopped earlier by the C4 guard. The guard is a regex and can be bypassed by unusual phrasing or miss other sensitive requests; it is not a privacy control.
4. **Only 3 intents exist**, taken verbatim from the supplied data. Real coverage would need a larger, reviewed knowledge base.
5. **Single-turn, English only**, no conversation memory, no confidence calibration (the 0.6 threshold was chosen by hand, not tuned).
6. "Route to support" returns the reference text only; no ticket or handoff is created.

## 7. Files
| Path | Purpose |
|---|---|
| `assistant.py` | The assistant |
| `run_eval.py` | Baseline + validation runner |
| `input/` | Original supplied CSVs (unchanged) |
| `output/baseline_results.csv` | Per-row results for all 24 records |
| `output/validation-results.csv` | Filled validation template (expected / observed / evidence) |
| `output/demo_transcript.txt` | Demo: raw input and output for each test |
