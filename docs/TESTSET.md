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
`pib_008.html` through `pib_013.html`. These document IDs are distinct from
the sources in the existing acronym-context and summary-passage inputs:
`task1_contexts.csv` uses `dap2020.pdf`, while `task2_passages.csv` contains
other document IDs, including `pib_007.html`, `pib_014.html`, and
`pib_015.html`. No existing training or dataset files were edited.

The test prompts and summaries were independently authored rather than
copied as rows from the training inputs. Keeping the source-document IDs
separate reduces direct text overlap, but cannot eliminate shared subject
matter or guarantee that a model has never encountered related facts during
pretraining. The set should therefore be treated as a small, source-grounded
evaluation set, not as proof of complete independence from all prior model
exposure.

A contamination check compared the 100 test inputs with the 3,911 rows in the
existing acronym-context and summary-passage inputs. It found no shared
document IDs, exact-text matches, shared 13-grams, or MinHash matches at the
project's 0.8 threshold. This check covers the input text, not model
pretraining exposure.

Some expected acronym expansions are shared with the source-derived training
glossary by design; the test measures expansion in independently written,
held-out contexts rather than novelty of the expansion label.
