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

- No quantitative model-quality scores are reported for the 100-item test set.
- `report/contamination.md` was generated with empty inputs. Its zeros are not
  evidence of no overlap; the CSVs exist, but the report was not generated
  from those records. `docs/TESTSET.md` describes a separate check that this
  report does not corroborate.
- `data/test/hallucination_audit.csv` contains two competing header rows. Its
  notes should not be treated as a reproducible metric without normalizing
  the file and preserving the review method.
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
- Regenerate the contamination report with actual records if it will be cited
  as evidence. Do not present the empty-input report as a successful
  contamination result.
- Treat the manual hallucination audit as qualitative review, not a benchmark.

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

**Documentation is substantially prepared, but external handoff is not yet
complete.** Before sending, add and verify the Drive link, confirm the adapter
package and restored demo directory, identify the release/tag, and fill in the
email recipient and sender fields. Run the final validation commands in
`docs/SUBMISSION_CHECKLIST.md`. The reported training values are historical;
no retraining or new model-quality measurement was performed for this review.
