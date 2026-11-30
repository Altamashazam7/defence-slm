# Final Results

## Dataset

| Task | Examples |
|---|---:|
| Acronym expansion | 3,684 |
| Summarisation | 220 |
| Refusal | 3 |
| **Total** | **3,907** |

## Model and training

- **Base model:** `Qwen/Qwen2.5-1.5B-Instruct`
- **Method:** QLoRA (4-bit base-model loading)
- **GPU:** Tesla T4
- **Epochs:** 1
- **Learning rate:** `2e-4`
- **Final training loss:** `0.05205`
- **Training runtime:** 2,380 seconds (about 39.7 minutes)

These are the values recorded for the original run; they were not reproduced
as part of this final documentation review.

## Evaluation

- **Automated software tests:** 88 passed in the final-review `pytest` run
  under Python 3.13. The project declares Python 3.11; repeat validation under
  that interpreter before handoff.
- **Qualitative demo checks:** DRDO acronym expansion, a DAP 2020 question,
  and refusal behaviour were recorded as successful.
- **Quantitative task-quality scores:** not reported.

The test suite and qualitative checks do not establish factual reliability or
safety. Additional evaluation artifacts and their limitations are documented
in `runs/evaluation_notes.md`, `runs/refusal_test.md`,
`data/test/hallucination_audit.csv`, and `docs/TESTSET.md`.

## Adapter

The trained adapter is supplied separately from the GitHub repository in the
submission package as `final_adapter.zip`. Restore it into
`models/final_adapter/` to run the demo.