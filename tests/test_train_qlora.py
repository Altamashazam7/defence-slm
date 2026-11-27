"""Tests for QLoRA preparation sanity checks without loading a model."""

import pytest

from slm_defence.train.train_qlora import (
    check_chat_template,
    check_dataset_not_empty,
    check_label_masking,
    tokenize_training_examples,
)


class _FakeTokenizer:
    chat_template = "test-template"

    def apply_chat_template(self, messages, *, tokenize, add_generation_prompt):
        rendered = [1, 2] if add_generation_prompt else [1, 2, 3, 4]
        return rendered if tokenize else "rendered chat"


def test_sanity_checks_accept_chat_and_masked_completion() -> None:
    tokenizer = _FakeTokenizer()
    tokenized = tokenize_training_examples(
        [{"task": "acronym", "prompt": "Prompt", "completion": "Answer"}],
        tokenizer,
    )

    check_dataset_not_empty(tokenized)
    check_chat_template(tokenizer)
    check_label_masking(tokenized)
    assert tokenized[0]["labels"] == [-100, -100, 3, 4]


def test_empty_dataset_failure_is_appended_to_debug_log(tmp_path) -> None:
    debug_log = tmp_path / "DEBUG_LOG.md"

    with pytest.raises(ValueError, match="check_dataset_not_empty failed"):
        check_dataset_not_empty([], debug_log_path=debug_log)

    assert "Training sanity check failure: check_dataset_not_empty" in (
        debug_log.read_text(encoding="utf-8")
    )
