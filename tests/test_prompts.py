"""Tests for Stage 7 prompt builders."""

import pytest

from slm_defence.train.prompts import build_task1_prompt, build_task2_prompt


def test_task1_prompt_uses_expected_fields() -> None:
    assert build_task1_prompt("Source context.", "AMC") == (
        "<task:acronym>\ncontext: Source context.\nterm: AMC\nanswer:"
    )


def test_task2_prompt_uses_expected_fields() -> None:
    assert build_task2_prompt("Source passage.") == (
        "<task:summarise>\ntext: Source passage.\nsummary:"
    )


@pytest.mark.parametrize(
    ("builder", "arguments"),
    [
        (build_task1_prompt, (" ", "AMC")),
        (build_task1_prompt, ("Context.", "")),
        (build_task2_prompt, ("\n",)),
    ],
)
def test_prompt_builders_reject_empty_fields(builder, arguments) -> None:
    with pytest.raises(ValueError):
        builder(*arguments)
