# Defence SLM

Defence SLM is a small, task-focused language-model project for contextual
acronym expansion and short summarisation of selected Indian defence
acquisition and public defence material. It also includes a small set of
refusal examples for requests outside the intended scope.

This is an educational research prototype, not an operational, intelligence,
procurement, or safety-critical system. It does not provide authoritative
advice and must not be used to make operational or procurement decisions.

## Assignment objective

The assignment is to prepare and evaluate a compact language model for two
bounded tasks:

1. Expand defence and procurement acronyms using the provided context.
2. Summarise short passages drawn from public defence sources.

The project also includes a few refusal examples covering requests for weapons
construction, classified information, or operational military instructions.
That small set is not a comprehensive safety policy.

## Dataset summary

The training loader's reported dataset comprises **3,907 supervised examples**:

| Task | Examples |
|---|---:|
| Contextual acronym expansion | 3,684 |
| Passage summarisation | 220 |
| Refusal | 3 |
| **Total** | **3,907** |

The counts reflect rows with the required inputs and targets, not the raw row
count of every intermediate CSV. The two-task source material is in
`data/interim/task1_contexts.csv` and
`data/interim/task2_reference_summaries.csv`; refusal examples are defined in
`src/slm_defence/train/refusal_dataset.py`. A separate manually labelled
100-item set is stored in `data/test/own_test_set_100.csv`. Its presence does
not mean that a model score on that set has been recorded.

## Data sources

The collected material includes:

- Defence Acquisition Procedure (DAP) 2020.
- Ministry of Defence annual reports for 2021–22, 2022–23, and 2023–24.
- A Standing Committee on Defence report.
- 16 archived PIB defence pages.
- A DRDO web page and the English Wikipedia article on DRDO.

Document-level provenance is recorded in [`data/sources.csv`](data/sources.csv).
Extracted text and extraction metadata are in `data/interim/`; original
documents are in `data/raw/`. The source register records when exact download
dates or archived-file-to-URL mappings were not retained. Recheck source terms
before redistribution or other reuse.

## Training process

The data loader builds chat-style user/assistant examples. The QLoRA
preparation code tokenizes the conversation and masks prompt tokens from the
loss, so supervision is applied to assistant completions. The reported run
used one epoch on a Tesla T4 GPU. Its recorded final training loss was
`0.05205` and its runtime was 2,380 seconds (about 39.7 minutes); these are
historical report values, not independently reproduced measurements.

`notebooks/kaggle_train.ipynb` currently prepares the model and trainer but
does not call the training loop. To include the summarisation labels when
running training, use `task2_reference_summaries.csv` explicitly as shown in
the reproducibility section. The default task-2 path in the preparation
helper points to the unlabelled `task2_passages.csv`, so relying on that
default will not include the 220 reference-summary examples.

## QLoRA configuration

The configuration in `src/slm_defence/train/train_qlora.py` uses
`Qwen/Qwen2.5-1.5B-Instruct` as the base model and sets:

- 4-bit NF4 loading with double quantisation.
- BF16 compute when supported by the GPU, otherwise FP16 on CUDA.
- LoRA rank `r=16`, alpha `32`, dropout `0.05`, and no bias adaptation.
- Target modules: `q_proj`, `k_proj`, `v_proj`, `o_proj`, `gate_proj`,
  `up_proj`, and `down_proj`.
- Per-device batch size `1`, gradient accumulation `8`, one epoch, and
  learning rate `2e-4`.
- Paged 8-bit AdamW and completion-only loss.

The 4-bit setting describes base-model loading during adapter training. It is
not evidence that a post-training quantised deployment model was produced.

## Evaluation summary

`report/final_results.md` records 84 passing software tests and qualitative
success for three demo checks: DRDO acronym expansion, a DAP 2020 question,
and refusal behaviour. The report does not include quantitative model-quality
scores such as accuracy or ROUGE, nor does it provide measured results for the
100-item labelled test set. Passing software tests should not be interpreted
as evidence that model outputs are factually reliable or safe.

## Demo

Python 3.11 is required. Install the project and its model-inference
dependencies, then run the interactive chat:

```bash
uv sync --extra train
uv run python scripts/chat_with_adapter.py
```

The script loads the base model and adapter from Hugging Face and
`models/final_adapter/`. It may require substantial memory and a network
connection for the base-model download. Ask a bounded acronym question or
paste a short public-source passage to summarise; enter `exit` or `quit` to end
the session. The demo does not retrieve source documents automatically, so
verify every answer against the original source.

## Reproducibility

From the repository root, install the locked dependencies and run the test
suite:

```bash
uv sync --extra train
uv run pytest
```

To prepare and explicitly run training with the labelled summary targets on a
CUDA-enabled environment, use:

```bash
uv run python -c "from pathlib import Path; from slm_defence.train.train_qlora import prepare_qlora_training; prepared = prepare_qlora_training(task2_path=Path('data/interim/task2_reference_summaries.csv')); result = prepared.trainer.train(); print(result.metrics)"
```

Training is hardware- and library-version-sensitive. The project does not
record a fixed random seed or guarantee bit-for-bit reproduction of the
reported loss, runtime, or adapter. The report's hardware and metrics should
be treated as recorded run notes, not a reproducibility guarantee.

## Repository structure

| Path | Purpose |
|---|---|
| `src/slm_defence/` | Data preparation, task logic, training, and evaluation code |
| `scripts/` | Source extraction, summary generation, and interactive inference |
| `configs/` | Configuration area |
| `data/raw/` | Archived source documents |
| `data/interim/` | Extracted text, task datasets, and metadata |
| `data/processed/` | Processed dataset area |
| `data/test/` | Labelled test data and audit files |
| `data/sources.csv` | Source and provenance register |
| `notebooks/` | Kaggle training-preparation notebook |
| `models/` | Adapter directory and packaged adapter artifact |
| `model_card/` | Model card |
| `report/` | Recorded results and contamination notes |
| `docs/` | Project explanations, test-set notes, and debug log |
| `tests/` | Automated unit and integration tests |
| `runs/` | Training run output area |
| `AI_USAGE.md` | AI assistance and human validation disclosure |
| `LIMITATIONS.md` | Known limitations and unfinished work |
