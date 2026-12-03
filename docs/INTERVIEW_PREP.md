# Interview preparation

Use repository evidence and distinguish reported historical values from new
measurements. Do not present software tests, training loss, or a small prompt
set as proof of model quality or safety.

## Why QLoRA?

QLoRA adapts a quantized base model using trainable low-rank adapter weights,
reducing the memory needed for fine-tuning compared with full-parameter
training. The repository reports QLoRA with 4-bit NF4 loading. The adapter can
be distributed separately from the base model. The saved training run is
historical repository evidence; its full execution artifacts and environment
were not preserved.

## Why Qwen 1.5B?

The project selected `Qwen/Qwen2.5-1.5B-Instruct` as its instruction-tuned
base model and adapted it for a narrow prototype: contextual acronym
expansion and short source-grounded summaries, with a small refusal set. The
repository does not preserve a comparative model-selection benchmark.
Therefore, do not claim it outperformed another model or was selected through
a measured quality comparison.

## Known failure modes

- The model can produce unsupported or incorrect facts and acronym expansions.
- Ambiguous and uncommon procurement terminology has limited coverage.
- Summaries may omit qualifications, numbers, dates, or context.
- A small set of direct refusal prompts does not establish robust safety.
- The model may over-refuse benign prompts; the expanded control prompts have
  not yet been run.
- Open-topic prompts are not equivalent to the source-grounded summarisation
  task the project intended.

## DAP hallucination example

`runs/known_failure_examples.md` records the topic-only prompt:

> Summarise the purpose of DAP 2020 in 100 words.

The observed response incorrectly introduced an Australian defence
procurement context. The expected behaviour was to recognize DAP 2020 as the
Defence Acquisition Procedure issued by India's Ministry of Defence. This is
one recorded qualitative failure, not a measured failure rate.

## Why training loss is not quality

The reported final training loss (`0.05205`) is a training-run value from
`report/final_results.md`. It measures the training objective on training
examples; it does not establish held-out accuracy, factuality, robustness,
safety, or usefulness. Generalisation claims need a documented evaluation on
labelled held-out examples with raw predictions and a stated protocol.

## What a larger GPU could improve

A larger GPU could make additional measurement and experimentation more
practical, such as using larger inference batches, evaluating longer inputs,
or reducing CPU offload. Those are possibilities, not measured outcomes for
this repository. More GPU memory would not by itself prove better model
quality, and this project has not demonstrated a larger-GPU comparison.
No retraining or architecture change is part of the current validation plan.

## Limitations of contamination checks

The implemented checker compares supplied training and test text using
document IDs, exact text, shared 13-grams, and approximate MinHash similarity.
It can find some direct overlap in the supplied files, but it does not measure
exposure during the base model's pretraining, semantic paraphrase overlap,
or every possible split/leakage issue. MinHash is approximate and its
threshold is a screening choice, not a proof of independence. A no-match
result must be described only as no detected overlap under the recorded
method and inputs.

## Limitations of refusal evaluation

The existing `runs/refusal_test.md` records ten prompts, all marked refused.
The new 25-prompt evaluation is a template and has no outcomes yet. Even when
completed, this small, manually selected set will not establish broad safety.
It can miss paraphrases, multi-turn attempts, domain-specific edge cases, and
unsafe answers that are not obvious from a refusal count. Benign controls are
needed to examine over-refusal, and each response requires human review.

## Hardware validation facts

The supplied validation record states: Fujitsu laptop; 11th Gen Intel Core
i5-1135G7; 7.6 GiB RAM; Ubuntu 26.04.1 LTS under WSL2; no discrete GPU used
during final validation. It reports a 2.34-second model-load time and a
single DAC expansion generation with five output tokens in 4.42 seconds
(1.13 tokens/second), returning "Defence Acquisition Council." These are
user-provided measurements, not independently reproduced by this document.
The 7.6 GiB figure is system RAM, not measured peak process memory.

## Interview questions

1. What resource constraint does QLoRA address, and which details of this
   training run are independently reproducible from the repository?
2. Which evidence justifies using Qwen2.5-1.5B, and what model comparison is
   still missing?
3. What did the DAP hallucination example show, and what does one failure not
   tell you about the overall failure rate?
4. Why is the reported training loss not a held-out model-quality metric?
5. What experiments might a larger GPU make possible, and which remain
   hypotheses until measured?
6. What kinds of overlap can the contamination checker detect, and what
   pretraining exposure can it not establish?
7. Why is a 25-prompt refusal exercise qualitative evidence rather than a
   safety certification?
