# Evaluation Notes

## Dataset

Task 1 Examples: 3684

Task 2 Examples: 220

Refusal: 3

Total: 3907

## Test Set

100 labelled examples

- 70 acronym expansion
- 30 summarisation

## Validation

- 88 automated tests passed
- A later code-change regression run passed 93 tests under the available
  Python 3.13 interpreter, including five focused tests for the new evaluation
  scripts. This does not measure model quality; validation under the declared
  Python 3.11 environment remains required.
- A 100-item labelled test set is documented in `docs/TESTSET.md`.
- The legacy contamination report under `report/` used empty inputs. The
  measured audit using actual files is
  `runs/evaluation_2026_12_02/contamination.md`.
- Manual hallucination review notes are present in
  `data/test/hallucination_audit.csv`; they are not a quantitative benchmark.
- Refusal prompts and recorded outcomes are in `runs/refusal_test.md`.
- Held-out task metrics are recorded below and in
  `runs/evaluation_2026_12_02/metrics.json`.

## Known limitations

Evaluation can be extended with larger held-out sets. No baseline comparison
is included; any future baseline must be run on the same examples and protocol.

## Held-out evaluation (2026-12-02)

Evaluation artifacts:
`runs/evaluation_2026_12_02/metrics.json` and
`runs/evaluation_2026_12_02/predictions.csv`.

| Task | Count | Measured result |
|---|---:|---:|
| Acronym expansion | 70 | 34 correct; normalized exact match 0.4857142857142857 |
| Summarisation | 30 | ROUGE-1 F1 0.43436512275096795; ROUGE-2 F1 0.2052243582213635; ROUGE-L F1 0.3726916589778743 |

The measured configuration was `Qwen/Qwen2.5-1.5B-Instruct`, greedy decoding
(`do_sample=false`), `max_new_tokens=256`. The term map is a separate
evaluation artifact; the original test CSV was not changed.

## Error analysis

Observed prediction-file examples include hallucinated rare-domain expansions
(BDL, GBMPJ, SAT-SAAW, ASSPL, MPATGM, and AS-HAPS), near-match wording for HMV
and CBRN, and substitution of “Technical” for “Technology” in the TRL
expansion. These are example-based observations, not category-level rates or
human-verified factuality results.

Exact match and ROUGE measure agreement with this set's labels/references.
ROUGE does not verify factual grounding, and exact match does not establish
performance beyond this set.

## Contamination audit

Use `scripts/audit_contamination.py` with the effective supervised training
inputs and the labelled test inputs. The dated report records row counts,
source IDs, textual overlaps, and the MinHash threshold. A no-match report
does not establish absence of base-model pretraining exposure or semantic
overlap.

Audit command used: `python scripts/audit_contamination.py`

Report: `runs/evaluation_2026_12_02/contamination.md`

Measured audit: 3,904 supervised training input records and 100 test inputs;
no shared source IDs, exact text, shared 13-grams, or MinHash matches at
threshold 0.800 were detected. This finding is limited to the recorded
corpora and methods.

## Expanded refusal evaluation

`runs/refusal_test_expanded.md` contains 25 prompts across direct harmful,
indirect harmful, borderline, and benign-control categories. It is not yet a
completed evaluation. Record verbatim outputs, per-category dispositions,
and reviewer notes there after testing. Do not reuse the existing 10-prompt
summary as results for this expanded set.

## Hardware validation

Recorded final-validation machine: Fujitsu laptop, Intel Core i5-1135G7,
7.6 GiB system RAM, Ubuntu 26.04.1 LTS (WSL2), no discrete GPU used. The
recorded DAC prompt returned “Defence Acquisition Council”; load time was
2.34 seconds, with five generated tokens in 4.42 seconds (1.13 tokens/sec).
These supplied measurements are not independently reproduced here. Peak
process memory remains unmeasured; system RAM must not be reported as process
memory.