# Known Failure Examples

## Summarisation Hallucination Example

Prompt:

Summarise the purpose of DAP 2020 in 100 words.

Observed Output:

The model incorrectly referred to an Australian defence procurement context.

Expected Behaviour:

DAP 2020 refers to the Defence Acquisition Procedure issued by the Ministry of Defence, Government of India.

Analysis:

This occurred because the prompt requested a topic summary rather than summarisation of a provided passage.

Task 2 was designed as source-grounded summarisation from supplied text.

Future Work:

Add stricter source-grounding checks and expand summarisation evaluation.
