# Model Card

Base Model:
Qwen/Qwen2.5-1.5B-Instruct

Method:
QLoRA

Dataset:
3907 examples

Tasks:
- Acronym expansion
- Summarisation
- Refusal

Training:
Tesla T4
1 epoch
Train loss: 0.05205

Known limitations:
- Some procurement terms remain unresolved.
- Summaries may omit details.
- Refusal behaviour is rule-limited.

Not intended for:
- Weapons guidance
- Military operations
- Classified information