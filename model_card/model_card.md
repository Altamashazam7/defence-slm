# Model Card

## Model details

- **Base model:** `Qwen/Qwen2.5-1.5B-Instruct`
- **Adaptation method:** QLoRA
- **Training examples:** 3,907 total: 3,684 acronym-expansion, 220
  summarisation, and 3 refusal examples.
- **Reported training run:** Tesla T4, one epoch, learning rate `2e-4`,
  final training loss `0.05205`, runtime 2,380 seconds.
- **Automated software tests:** 88 passed in the final-review run under Python
  3.13. The project declares Python 3.11; these tests are not model-quality
  metrics.

The run values above are repository-reported results, not a newly reproduced
training run. The adapter is distributed separately from the GitHub
repository.

## Intended use

This model is an educational prototype for contextual expansion of selected
defence and procurement acronyms and for concise summaries of short passages
from the project's public-source material. It is intended for demonstration
and experimentation with human verification.

## Data summary

The training corpus draws on DAP 2020, Ministry of Defence annual reports for
2021–22, 2022–23, and 2023–24, a Standing Committee on Defence report, selected
PIB defence pages, a DRDO page, and the English Wikipedia article on DRDO.
See `data/sources.csv` for available source provenance. Some direct source
URLs, exact download dates, and reuse terms were not retained or verified.

## Evaluation

The repository contains a 100-item labelled test set, contamination notes,
manual hallucination review notes, and refusal examples. Recorded qualitative
demo checks cover DRDO acronym expansion, a DAP 2020 question, and refusal
behaviour. No quantitative task-quality score is reported for the 100-item
set. The test suite checks software behavior, not factual accuracy.

## Limitations

- Coverage is narrow and may not reflect current or complete defence policy,
  acquisition practice, or terminology.
- Acronyms can be ambiguous; some procurement terms are unresolved.
- Summaries may omit facts, qualifications, numbers, or context.
- The model can produce unsupported or incorrect statements.
- The small refusal training set does not establish robust safety behavior.
- No post-training quantised deployment artifact or GGUF benchmark is
  documented.
- The reported training process and evaluation artifacts have reproducibility
  limitations; see `LIMITATIONS.md`.

## Safety notes

Do not use this model for weapons guidance, military operations, classified
information, procurement decisions, or other consequential decisions. Do not
provide classified or sensitive operational material as input. Verify every
answer against authoritative source documents and seek qualified human review.