# Contamination audit run

This report was generated from non-empty CSV inputs by `scripts/audit_contamination.py`.

## Inputs and included rows

- Task 1 input CSV: `data/interim/task1_contexts.csv`
- Task 1 training CSV rows read: 3691
- Task 1 complete training rows included: 3684
- Task 2 input CSV: `data/interim/task2_reference_summaries.csv`
- Task 2 training CSV rows read: 220
- Task 2 complete supervised training rows included: 220
- Test input CSV: `data/test/own_test_set_100.csv`
- Test input rows included: 100
- Training records compared: 3904
- Test records compared: 100

## Shared source-document IDs

- None detected among the recorded source IDs.

Training inputs are the contexts/source passages used by the supervised loader; expected completions are not compared as model inputs.
Test document identifiers are read from the test CSV `Source:` notes. The source-ID comparison is exact-string matching; verify that training and test source identifiers use the same naming convention.
The underlying helper's document-ID section compares unique record IDs; the shared-source-ID section above is the source-document comparison.

This textual check cannot determine whether the base model saw related material during pretraining and does not prove complete independence.

---
# Contamination audit

This first-pass audit compares supplied train and test records. An empty result means no records were supplied or no overlap was found.

- MinHash Jaccard threshold: 0.800
- Document ID overlaps: 0
- Exact text overlaps: 0
- Shared 13-gram pairs: 0
- MinHash-similar pairs: 0

## Overlapping document IDs


## Exact text overlaps

- None

## 13-gram overlaps

- None

## MinHash overlaps

- None

MinHash is an approximate similarity screen; findings should be reviewed against the underlying passages.
