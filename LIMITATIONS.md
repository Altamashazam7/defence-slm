# Limitations and unfinished work

Defence SLM is a small research prototype trained on a narrow collection of
public material. The model and its safeguards are not suitable for operational
use, authoritative advice, or decisions with legal, financial, procurement,
or safety consequences.

## Domain coverage

Coverage is limited to selected Indian defence acquisition material, three
Ministry of Defence annual reports, one Standing Committee report, selected
PIB pages, and two DRDO-related web pages. This is not a comprehensive
representation of defence policy, military history, current events, law,
procurement practice, or the views of all relevant institutions. Sources may
be incomplete, dated, or revised after collection.

The source register does not preserve exact download dates for the archived
documents. Direct download URLs and file-to-page mappings are also missing
for some sources. Review `data/sources.csv` and verify the source itself
before relying on or redistributing derived material. Public availability
does not by itself establish permission to reuse or redistribute a document.

## Summarisation

Summaries may omit qualifications, numbers, dates, context, or exceptions.
The model is not guaranteed to preserve every material detail, distinguish
proposals from completed actions, or correctly attribute a statement. Always
compare a generated summary with the original passage.

## Hallucinations and evaluation

The model can produce fluent but unsupported statements, incorrect expansions,
or fabricated details. A refusal example or a successful demo does not prevent
these errors. The recorded final results report qualitative demo outcomes and
software-test results, but no quantitative model-quality scores are recorded
for the 100-item labelled set. The test set is small and cannot establish
reliability across the domain.

## Procurement terminology

Terminology and acronym coverage is incomplete and source-dependent.
Abbreviations may have multiple meanings, and procurement language can vary
between documents, services, and time periods. The model may miss uncommon
terms or expand an acronym incorrectly when context is ambiguous. Verify
terms against the controlling source or an authoritative glossary.

## Training and reproducibility

The reported base model is `Qwen/Qwen2.5-1.5B-Instruct`; the reported method
is QLoRA. The documented dataset has 3,907 examples and the reported final
training loss is `0.05205`. The repository records 88 passing automated
software tests, which do not measure model quality.

The reported run used QLoRA with the base model loaded in 4-bit NF4. This is
not post-training quantisation of the adapter or an exported deployment
model. No completed quantised deployment artifact is documented, and no GGUF
conversion or GGUF inference benchmark was performed.

The committed Kaggle notebook prepares a trainer but does not invoke its
training loop. In addition, the training helper's default task-2 input is
`task2_passages.csv`, which contains passages without target summaries. To
include the 220 labelled summaries, training must explicitly use
`task2_reference_summaries.csv`. The reported result therefore cannot be
reproduced by running the notebook unchanged. A fixed seed and a complete
environment-and-run manifest are not recorded, so identical metrics are not
guaranteed even when the labelled input is selected.

The contamination report at `report/contamination.md` was generated with
empty train/test inputs; its zero counts are not evidence of no overlap.
`docs/TESTSET.md` separately describes an overlap check; the current report
was not generated from those train/test CSVs, so it does not corroborate that
separate check. The hallucination audit CSV contains manual notes, not a
quantitative benchmark, and currently has inconsistent header rows.

## Future improvements

- Preserve retrieval-ready source metadata, exact download dates, revision
  identifiers, and document-to-URL mappings.
- Review source-specific licensing and attribution terms before releasing
  data or derived artifacts.
- Add broader, independently reviewed coverage and obtain domain-expert
  validation for terminology and labels.
- Add a reproducible training command or notebook cell that uses the labelled
  summary targets, records a seed and environment, and saves run metadata.
- Evaluate on a held-out, human-reviewed set with task-specific metrics and
  error analysis; report results separately for acronym expansion,
  summarisation, and refusal behavior.
- Test factual support, citation behavior, out-of-domain prompts, and
  false-positive and false-negative safety cases.
- Complete post-training quantisation only if needed, validate the resulting
  artifact, and benchmark GGUF quality, memory use, and latency against the
  unquantised adapter.
- Improve safeguards and make human verification and escalation requirements
  explicit for any downstream application.

  Known failure mode:

When asked to summarise a topic without being provided a source passage, the model may generate unsupported information.

The summarisation task was trained and evaluated as source-grounded summarisation rather than open-domain question answering.