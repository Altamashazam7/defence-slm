# Explaining the repository

## Repository structure

- `src/slm_defence/` contains the installable Python package.
- `tests/` contains automated checks for project behavior.
- `configs/` is reserved for project configuration.
- `data/raw/`, `data/interim/`, `data/processed/`, and `data/test/` separate
  data by processing stage. Source provenance belongs in `data/sources.csv`.
- `docs/` contains project documentation.
- `model_card/`, `notebooks/`, `report/`, and `runs/` are reserved for model
  documentation, exploration, reporting, and run outputs.
- `Makefile` and `.github/workflows/ci.yml` provide local command placeholders
  and continuous integration checks.

Only the scope-filter functionality is implemented at this stage. The other
directories and Makefile targets do not imply that later-stage work is done.

## Scope filter

The scope filter uses a short, explicit list of case-insensitive regular
expressions to flag classified or restricted material, sensitive operational
information, and weapon construction or use instructions. `patterns.py` names
each pattern and its category. `filter_text` in `filter.py` returns immutable
dataclasses with the allow/block decision, categories, and matched text for
review.

This is a simple screening aid, not a classifier or a security boundary.
It can miss phrasing that is not represented by a rule and can flag wording
that needs human interpretation. Review flagged material and assess false
negatives before using the filter for any consequential decision.

## Explaining the code in an interview

1. Describe the goal and why excluded content is grouped into explicit
   categories.
2. Walk through how named patterns in `patterns.py` are applied to input text
   and collected as structured evidence in `filter.py`.
3. Explain that an empty match list means the text passes this preliminary
   screen, not that it is proven safe or appropriate.
4. Show how tests cover allowed procurement and acronym text, blocked
   categories, and false-positive cases.
5. Discuss limitations honestly: this baseline is rule-based, phrase coverage
   is incomplete, and any future evaluation needs measured evidence.
