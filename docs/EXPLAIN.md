# Explaining the repository

## Project components

- `src/slm_defence/extract/` extracts text and quality metadata from source
  PDFs and HTML pages.
- `src/slm_defence/tasks/task1/` prepares contextual acronym examples.
- `src/slm_defence/tasks/task2/` prepares passages, validates summaries, and
  builds summarisation data.
- `src/slm_defence/train/` assembles supervised examples, refusal examples,
  prompts, and QLoRA training preparation.
- `src/slm_defence/eval/` contains task metrics, hallucination review helpers,
  and contamination comparison logic.
- `src/slm_defence/split/` and `src/slm_defence/dedup/` contain dataset
  splitting and deduplication helpers.
- `src/slm_defence/scope_filter/` implements a rule-based screening aid.
- `scripts/` contains source extraction, teacher-summary generation, and
  adapter chat commands.
- `tests/` covers package behavior. Data provenance and reports are under
  `data/`, `docs/`, `report/`, and `runs/`.

## Scope filter

The scope filter uses named, case-insensitive regular expressions to flag
selected categories of restricted or harmful material. It is a preliminary
screening aid, not a classifier or a security boundary. It can miss
unrepresented phrasing and flag text that requires human interpretation.
Passing the filter does not prove that content is safe or appropriate.

## Command status

Run the supported test suite with `pytest`. The Makefile currently contains
reserved workflow targets that are not implemented; their presence does not
mean extraction, evaluation, quantisation, or benchmarking can be run through
those targets. Use the documented scripts and Python APIs for the components
that are implemented.
