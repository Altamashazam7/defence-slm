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
- [ ] 100-item labelled test set and evaluation/contamination notes.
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

## Email

- **To:** [Enter the assignment contact/recipient email address(es).]
- **Subject:** `Promact Infotech Defence SLM Assignment Submission - [Your Name]`
- **Include:** repository and release links, Drive adapter link, and submission
  package attachment or download location.

## Completion status

Complete the link and recipient fields and verify access to the external
adapter before sending. The repository alone does not include the adapter.
