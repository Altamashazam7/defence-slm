# Own labelled test set

`data/test/own_test_set_100.csv` contains 100 manually curated items: 70
acronym-expansion items and 30 summarisation items. Its columns are `id`,
`task`, `input`, `expected_output`, and `notes`.

## Label creation

Acronym labels were taken from explicit definitions in the project sources,
including the source-derived glossary, and checked against the cited
Press Information Bureau (PIB) context documents. Inputs were written as
short, source-grounded contexts; the expected output is the corresponding
expansion. Where an abbreviation could have multiple meanings, the context
and notes identify the source-specific reading. Notes also disclose cases
where a source uses a plural equipment name but the label uses the singular
acronym headword.

Summarisation inputs are short excerpts from the cited PIB documents. Their
expected outputs were written manually as concise summaries, retaining only
claims stated in each excerpt. Notes identify the source and clarify the
scope of each label.

## Example selection

The examples cover procurement announcements, equipment descriptions,
acquisition proposals, budget reporting, and defence organisations and
processes. Multiple contexts are included for some acronyms so the set tests
expansion in more than one sentence rather than relying on a single memorised
example. Summary excerpts were selected to cover distinct announcements,
systems, approval proposals, and budget or policy information.

## Contamination precautions

The test items cite `pib_001.html` through `pib_006.html` and
`pib_008.html` through `pib_013.html`. The test notes record those source
identifiers, but source-ID separation alone does not establish text-level
independence from training inputs.

The test prompts and summaries were independently authored rather than
copied as rows from the training inputs. Keeping the source-document IDs
separate reduces direct text overlap, but cannot eliminate shared subject
matter or guarantee that a model has never encountered related facts during
pretraining. The set should therefore be treated as a small, source-grounded
evaluation set, not as proof of complete independence from all prior model
exposure.

The committed `report/contamination.md` is an empty-input report and does not
provide evidence about overlap in the repository datasets. A separate audit
was run with `scripts/audit_contamination.py`; see
`runs/evaluation_2026_12_02/contamination.md` for the actual inputs, counts,
and results. It compared 3,904 effective supervised input records with the
100 test inputs and detected no shared source IDs, exact text, shared 13-grams,
or MinHash pairs at threshold 0.800. The dated result applies only to the
recorded files and methods; it cannot establish absence of base-model
pretraining exposure or complete independence.

Some expected acronym expansions are shared with the source-derived training
glossary by design; the test measures expansion in independently written,
held-out contexts rather than novelty of the expansion label.

## Evaluation tooling

The model's task-1 prompt requires both a context and an acronym term. This
CSV currently has no `term` column. The evaluation runner does not guess terms
or modify this test file. Its separate term map is
`runs/evaluation_2026_12_02/task1_terms_template.csv`; the evaluator consumes
that sidecar via `--task1-terms`. Summary evaluation uses the existing `input`
and `expected_output` fields directly.
