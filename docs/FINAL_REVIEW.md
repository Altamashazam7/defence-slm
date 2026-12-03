# Final submission review

## Strengths

- Focused assignment scope: contextual acronym expansion, short
  summarisation, and a small set of refusal examples.
- Dataset counts are documented as 3,907 examples: 3,684 acronym-expansion,
  220 summarisation, and 3 refusal examples.
- Base model, QLoRA settings, reported training loss, runtime, and GPU are
  recorded without claiming a new training run.
- A 100-item manually labelled test set, refusal notes, contamination notes,
  and hallucination review notes are present.
- Demo instructions explain that the adapter is external and must be restored
  under `models/final_adapter/`.
- Limitations, source provenance gaps, and AI assistance are disclosed.

## Weaknesses

- Quantitative results are now recorded for the 100-item held-out set:
  acronym exact match 34/70 (0.4857142857142857), and summary ROUGE-1/2/L F1
  0.43436512275096795 / 0.2052243582213635 / 0.3726916589778743. These are
  text metrics, not factuality or safety scores.
- `report/contamination.md` was generated with empty inputs. Its zeros are not
  evidence of no overlap; the CSVs exist, but the report was not generated
  from those records. A separate text audit is recorded in
  `runs/evaluation_2026_12_02/contamination.md`; it does not assess
  base-model pretraining exposure.
- `data/test/hallucination_audit.csv` currently contains one CSV header and
  ten manual review rows. These notes are not a quantitative benchmark.
- The Kaggle notebook prepares training but does not start it. The training
  helper's default task-2 input is unlabelled passages, so labelled summary
  data must be selected explicitly for any future run.
- Exact source download dates and some direct source URLs/reuse terms are
  missing or unverified.
- Post-training quantisation and GGUF benchmarking were not performed.
- The final review test run used Python 3.13, while `pyproject.toml` declares
  Python 3.11 only. Repeat the requested final validation in the declared
  Python 3.11 environment before sending.

## Risks to resolve before sending

- Replace the Drive-link field with a verified link and confirm recipient
  access.
- Confirm the submission package contains the adapter archive and test that
  it restores to `models/final_adapter/`.
- Publish or identify the intended GitHub release/tag; a release page alone
  does not identify a release version.
- Fill in the correct email recipients and sender name.
- Cite the dated audit for repository text overlap only; do not present the
  legacy empty-input report as a successful contamination result.
- The completed audit compared 3,904 supervised inputs with 100 test inputs
  and detected no shared source IDs, exact text, 13-gram, or MinHash matches
  at threshold 0.800. It does not assess base-model pretraining exposure.
- Treat the manual hallucination audit as qualitative review, not a benchmark.
- The expanded refusal prompt file is a template until outputs are recorded
  and reviewed. Keep performance claims limited to the measured 100-item
  results.

## Interview questions to prepare for

1. Why was `Qwen/Qwen2.5-1.5B-Instruct` adapted with QLoRA, and what do the
   NF4, rank, alpha, and target-module settings control?
2. How were acronym labels and reference summaries grounded in source
   documents, and how were ambiguous terms handled?
3. What does the 100-item test set measure, and what does its contamination
   check not establish?
4. How would you measure summary factuality and acronym accuracy on a larger,
   held-out set?
5. Why are three refusal training examples insufficient to establish robust
   safety behavior?
6. What additional work would be required to export and benchmark a GGUF model?

## Submission status

**Evaluation is recorded, but external handoff is not yet complete.** Before
sending, add and verify the Drive link, confirm the adapter package and
restored demo directory, identify the release/tag, and fill in the email
recipient and sender fields. Run the final validation commands in
`docs/SUBMISSION_CHECKLIST.md`. The reported training values are historical;
no retraining was performed.
