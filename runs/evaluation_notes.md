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
- A 100-item labelled test set is documented in `docs/TESTSET.md`.
- The contamination report currently committed under `report/` was generated
  with empty input collections; its zero counts are not a measured no-overlap
  result.
- Manual hallucination review notes are present in
  `data/test/hallucination_audit.csv`; they are not a quantitative benchmark.
- Refusal prompts and recorded outcomes are in `runs/refusal_test.md`.
- No quantitative model-quality metrics are reported for the labelled test
  set.

## Known limitations

Evaluation can be extended with larger held-out benchmarks and baseline comparisons.