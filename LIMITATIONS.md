# Limitations and unfinished work

Defence SLM is a small research prototype trained on a limited collection of
publicly available defence-related material. The model and its safeguards are
not suitable for operational use, authoritative advice, or decisions with
legal, financial, procurement, or safety consequences.

## Domain coverage

Coverage is limited to selected Indian defence acquisition material, Ministry
of Defence annual reports, one Standing Committee report, selected PIB pages,
and two DRDO-related web pages. This is not a comprehensive representation of
defence policy, military history, current events, law, procurement practice,
or the views of all relevant institutions. Sources may be incomplete, dated,
or revised after collection.

The source register should be independently verified before relying on or
redistributing derived material. Public availability does not by itself
establish permission to reuse or redistribute a document.

## Summarisation

Summaries may omit qualifications, numbers, dates, context, or exceptions.
The model is not guaranteed to preserve every material detail, distinguish
proposals from completed actions, or correctly attribute a statement. Always
compare a generated summary with the original passage.

A known failure mode is the generation of unsupported information when asked
to summarise a topic without providing a source passage. The summarisation
task was trained on source-grounded inputs. Behaviour on topic-only prompts
and open-domain questions has not been formally evaluated.

### Example

Prompt:

> Summarise the purpose of DAP 2020 in 100 words.

Observed output:

> Defence Acquisition Procedure (DAP) 2020 is an annual process that outlines how Australian Defence Procurement Agency will acquire new defence equipment and services for the Australian Defence Force.

Issue:

The response incorrectly introduced an Australian procurement context that was
not requested.

Likely cause (not tested):

The prompt requested a topic summary rather than summarisation of a supplied
source passage.

## Hallucinations and evaluation

The model can produce fluent but unsupported statements, incorrect expansions,
or fabricated details. A successful refusal or demo response does not
guarantee factual correctness.

The repository includes qualitative evaluation artifacts, refusal-testing
evidence, manual hallucination review notes, and a 100-item labelled test set.
However, no quantitative benchmark results are currently reported for the
released adapter. As a result, model quality should not be inferred from
software-test results alone.

The labelled test set is relatively small and cannot establish reliability
across the broader domain.

## Procurement terminology

Terminology and acronym coverage is incomplete and source-dependent.
Abbreviations may have multiple meanings, and procurement language can vary
between documents, services, and time periods.

The model may miss uncommon terms or expand an acronym incorrectly when
context is ambiguous. Verify terminology against the controlling source or an
authoritative glossary.

The current evaluation set contains limited coverage of ambiguous acronyms and
uncommon procurement terminology.

## Training and reproducibility

The reported base model is `Qwen/Qwen2.5-1.5B-Instruct` and the training
method is QLoRA.

The documented dataset contains 3,907 examples and the reported final
training loss is `0.05205`.

The repository records 88 passing automated software tests. These tests verify
software behaviour and repository functionality; they do not measure model
quality.

The reported training configuration used QLoRA with the base model loaded in
4-bit NF4 format. This does not constitute a completed deployment
quantisation workflow, and no GGUF conversion or GGUF benchmarking was
performed.

The repository contains the training notebook and training scripts used for
the project. However, executed notebook outputs and `trainer_state.json` from
the original Kaggle training run were not preserved and therefore are not
included.

The released adapter, training configuration, reports, and project
documentation are provided as the primary evidence of training.

The committed notebook may require additional configuration and dataset
selection steps to reproduce the reported training run.

## Data extraction and contamination checks

One annual report yielded substantially less extracted text than expected and
should be independently revalidated before being relied upon as complete.

The contamination analysis included in the repository should also be
independently reverified before being treated as evidence of non-overlap.

The hallucination audit consists of manual review notes and should not be
interpreted as a quantitative benchmark.

## Future improvements

- Preserve richer source metadata, download records, and document revision
  information.
- Expand coverage with additional defence and procurement documents.
- Add larger human-reviewed held-out evaluation sets.
- Report quantitative metrics separately for acronym expansion,
  summarisation, and refusal behaviour.
- Improve evaluation coverage for ambiguous acronyms and procurement terms.
- Record training seeds, environment manifests, and run metadata.
- Improve factuality checks and source-grounding safeguards.
- Perform deployment-focused quantisation and benchmark memory, latency,
  and quality changes against the released adapter.
- Add broader safety evaluation and human-review requirements for downstream
  applications.