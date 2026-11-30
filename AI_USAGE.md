# AI assistance and human validation

This disclosure distinguishes AI-assisted work from checks performed by
people or by deterministic tools. The repository does not contain a complete
prompt log, model-version record, or per-change attribution, so individual
lines of code and exact dates cannot reliably be assigned to a particular
assistant.

## Microsoft Copilot

Microsoft Copilot was used as a development assistant for code and
documentation work, including drafting, implementation suggestions, and
review prompts. Its suggestions were treated as proposals rather than
authoritative answers. The repository does not preserve the exact prompts,
model version, or a complete list of accepted and rejected suggestions.

## Claude

Claude was also used as an AI assistant during project work for
problem-solving and review assistance. The project does not retain a
session-by-session record of which changes or decisions came from Claude, nor
the exact model version, prompts, or dates. No claim is made that every
component was independently reviewed by Claude.

## AI-generated code review process

AI-generated code and review feedback are advisory. A review suggestion must
be checked against the surrounding implementation, expected behavior, data
formats, and relevant tests before it is accepted. Reviewers should verify
claims directly in the repository and reject unsupported assertions, unsafe
defaults, or changes that broaden scope without a requirement. An AI review
does not replace a human review, test run, or domain-expert assessment.

No complete audit trail of AI review prompts or per-suggestion dispositions
is committed with this project. The documented process describes the review
standard; it is not a claim that every historical change has a retained
review transcript.

## Human validation

Human validation included checking source-grounded labels and summaries and
maintaining a manually curated 100-item set described in
`docs/TESTSET.md`. That document also records a train/test text-overlap check
and its scope. During this final review, `pytest` completed with 88 passing
tests on Python 3.13. The project declares Python 3.11, so the suite should
also be rerun under that supported interpreter before handoff. These tests
check software behavior, not model quality. The report does not provide
quantitative model evaluation scores on the 100-item set.

Outputs, data licensing, and source claims still require review by a
knowledgeable human before reuse. No AI assistant's output should be treated
as an authoritative defence, legal, procurement, or operational source.