# Submission checklist

## Links

- **Repository:** https://github.com/Altamashazam7/defence-slm
- **GitHub release:** https://github.com/Altamashazam7/defence-slm/releases
  - Confirm the intended release/tag is published before sending.
- **Drive adapter link:** [Insert the verified, accessible Drive URL before
  sending.]

## Required deliverables

- [ ] GitHub repository link and the intended release/tag.
- [ ] Submission package containing `final_adapter.zip`.
- [ ] Drive link to the same adapter package, with access tested for the
  recipient.
- [ ] README, model card, AI-usage disclosure, limitations, and source register.
- [x] 100-item labelled test set and evaluation/contamination notes.
- [ ] Refusal test notes and hallucination audit artifact.
- [ ] Final review report.
- [ ] Verify the adapter is not expected to be present in GitHub and restore it
  under `models/final_adapter/` for the demo.

## Final validation commands

Run from the repository root in Python 3.11:

```bash
uv sync --extra train
pytest
```

After restoring the adapter into `models/final_adapter/`, verify the demo:

```bash
uv run python scripts/chat_with_adapter.py
```

Do not run training as part of this final validation. Do not report fresh
model-quality metrics unless a documented evaluation was actually performed.

## Held-out evaluation commands

Run from the repository root in WSL Bash. Restore the adapter before running
inference. The completed acronym-term sidecar is at
`runs/evaluation_2026_12_02/task1_terms_template.csv`; the source test CSV was
not changed. The held-out evaluation has been run and its outputs are saved at
`runs/evaluation_2026_12_02/metrics.json` and
`runs/evaluation_2026_12_02/predictions.csv`.

- [x] Run held-out evaluation and save metrics/predictions.
- [x] Run contamination audit on the effective supervised input files.
- [ ] Complete and review the expanded 25-prompt refusal evaluation.

```bash
uv run python scripts/evaluate_own_test_set.py \
  --task1-terms runs/evaluation_2026_12_02/task1_terms_template.csv
```

Both tools write to `runs/evaluation_YYYY_MM_DD/` and refuse to overwrite
their own existing outputs. If repeating a run on the same day, provide a new
`--output-dir` under `runs/` rather than deleting earlier evidence.

The completed repository-text contamination audit is recorded in
`runs/evaluation_2026_12_02/contamination.md`. To repeat it without
overwriting that result:

```bash
uv run python scripts/audit_contamination.py \
  --output-dir runs/evaluation_2026_12_02/audit_repeat_01
```

The test CSV contains 70 acronym items and 30 summary items. The contamination
audit does not measure base-model pretraining exposure. To collect the 25
refusal outputs, run `uv run python scripts/chat_with_adapter.py`, enter each
prompt from `runs/refusal_test_expanded.md`, and record verbatim responses and
human dispositions there.

## Email

- **To:** [Enter the assignment contact/recipient email address(es).]
- **Subject:** `Promact Infotech Defence SLM Assignment Submission - [Your Name]`
- **Include:** repository and release links, Drive adapter link, and submission
  package attachment or download location.

## Completion status

Complete the link and recipient fields and verify access to the external
adapter before sending. The repository alone does not include the adapter.
