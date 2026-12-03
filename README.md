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
100-item set is stored in `data/test/own_test_set_100.csv`. The held-out
evaluation of this set is recorded in `runs/evaluation_2026_12_02/`.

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
does not call the training loop. The `prepare_qlora_training` helper accepts
`task2_reference_summaries.csv` explicitly; its default task-2 path points to
the unlabelled `task2_passages.csv`, so relying on that default will not
include the 220 reference-summary examples.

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

The latest `uv run pytest` run passed **93 automated tests**. The repository
records held-out model-quality results for the 100-item labelled test set.

| Task | Count | Result |
|---|---:|---:|
| Acronym expansion | 70 | 34 correct (48.57% normalized exact match) |
| Summarisation | 30 | ROUGE-1 F1 0.434, ROUGE-2 F1 0.205, ROUGE-L F1 0.373 |

These results are recorded in
[`runs/evaluation_2026_12_02/metrics.json`](runs/evaluation_2026_12_02/metrics.json)
and
[`runs/evaluation_2026_12_02/predictions.csv`](runs/evaluation_2026_12_02/predictions.csv).
The repository also records qualitative demo checks for DRDO acronym expansion,
a DAP 2020 question, and refusal behaviour. Software tests and qualitative
checks are not model-quality benchmarks.

Evaluation assets:

- `data/test/own_test_set_100.csv`: 70 acronym-expansion and 30 summarisation
  examples with manually prepared labels.
- `docs/TESTSET.md`: label provenance and the documented overlap-check scope.
- `runs/evaluation_2026_12_02/contamination.md`: completed contamination audit.
- `data/test/hallucination_audit.csv`: manual source-level review notes, not a
  quantitative or independently reproducible benchmark.
- `runs/refusal_test.md`: recorded refusal prompts and outcomes.
- `runs/evaluation_notes.md` and `report/final_results.md`: recorded run and
  evaluation summaries.

### Contamination audit

The completed audit compared:

- 3904 effective supervised training inputs
- 100 labelled test inputs
- 0 exact overlaps
- 0 shared 13-grams
- 0 MinHash matches at threshold 0.800

See
[`runs/evaluation_2026_12_02/contamination.md`](runs/evaluation_2026_12_02/contamination.md).
"This audit applies only to the recorded training and test corpora and does not establish independence from base-model pretraining data."

Passing software tests or qualitative checks should not be interpreted as
evidence that model outputs are factually reliable or safe.

## Demo

Python 3.11 is required. Install the project and its model-inference
dependencies, then run the interactive chat:

```bash
unzip FINAL_SLM.zip
cd defence_slm_release

uv sync --extra train
uv run python scripts/chat_with_adapter.py
```

The script loads the base model and adapter from Hugging Face and
`models/final_adapter/`. The adapter is **not stored in GitHub**. It is
included in the assignment submission package and is also distributed via the
Drive link in [Submission links](#submission-links). Restore or extract the
adapter so its files are inside `models/final_adapter/` before launching the
demo. The directory must contain the PEFT adapter files, not another nested
`final_adapter` directory.

The demo may require substantial memory and a network connection to download
the base model. Ask a bounded acronym question or paste a short public-source
passage to summarise; enter `exit` or `quit` to end the session. The demo does
not retrieve source documents automatically, so verify every answer against
the original source.

## Reproducibility

From the repository root, install the locked dependencies and run the test
suite:

```bash
unzip FINAL_SLM.zip
cd defence_slm_release

uv sync --extra train
uv run pytest
uv run python scripts/chat_with_adapter.py
```

The repository records the original run configuration and reported metrics,
but does not guarantee bit-for-bit reproduction: a fixed random seed and a
complete run manifest are not recorded. Training is hardware- and
library-version-sensitive. No retraining is required to run the demo.

## Known limitations

The system has narrow public-source coverage, may omit details in summaries,
and can produce unsupported or incorrect claims. Procurement terminology and
acronym coverage is incomplete. Refusal examples are limited, and neither the
software tests nor qualitative demo checks establish safety or factual
reliability. The reported QLoRA run used 4-bit loading for the base model;
post-training quantisation and GGUF benchmarking were not completed. See
[`LIMITATIONS.md`](LIMITATIONS.md) for details.

## Submission links

- Repository: [Altamashazam7/defence-slm](https://github.com/Altamashazam7/defence-slm)
- GitHub Releases page: [Releases](https://github.com/Altamashazam7/defence-slm/releases)
  (no specific release tag is identified in this repository).
- Adapter in the submission package: `final_adapter.zip`.
- Adapter package Drive link: [FINAL_SLM.zip](https://drive.google.com/file/d/1lYL5RiaL7v-Jcfe9z0xuQBEWMENXOoSq/view)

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
| `docs/SUBMISSION_CHECKLIST.md` | Final delivery checklist |
| `docs/FINAL_REVIEW.md` | Submission review findings |
