"""Tests for the adapter chat CLI without loading a model."""

import importlib.util
from pathlib import Path

_SCRIPT_PATH = Path(__file__).resolve().parents[1] / "scripts" / "chat_with_adapter.py"
_SPEC = importlib.util.spec_from_file_location("chat_with_adapter", _SCRIPT_PATH)
assert _SPEC is not None and _SPEC.loader is not None
_MODULE = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(_MODULE)
chat_loop = _MODULE.chat_loop
generate_response = _MODULE.generate_response


def test_chat_loop_generates_responses_and_exits_on_command() -> None:
    messages = iter(["What does DRDO stand for?", "exit"])
    prompts = []
    responses = []

    chat_loop(
        lambda message: prompts.append(message)
        or "Defence Research and Development Organisation",
        input_fn=lambda _prompt: next(messages),
        output_fn=responses.append,
    )

    assert prompts == ["What does DRDO stand for?"]
    assert responses == ["Assistant: Defence Research and Development Organisation"]


def test_chat_loop_quit_is_case_insensitive() -> None:
    messages = iter(["quit"])

    chat_loop(
        lambda _message: "unused",
        input_fn=lambda _prompt: next(messages),
        output_fn=lambda _response: None,
    )


def test_generate_response_uses_chat_template_and_decodes_only_new_tokens() -> None:
    class FakeInputs(dict):
        def to(self, _device):
            return self

    class FakeTokenizer:
        pad_token_id = 0

        def apply_chat_template(self, messages, *, tokenize, add_generation_prompt):
            assert messages == [
                {"role": "user", "content": "What does DRDO stand for?"}
            ]
            assert tokenize is False
            assert add_generation_prompt is True
            return "rendered prompt"

        def __call__(self, prompt, *, return_tensors):
            assert prompt == "rendered prompt"
            assert return_tensors == "pt"
            return FakeInputs(input_ids=FakeInputIds([[1, 2]]))

        def decode(self, tokens, *, skip_special_tokens):
            assert tokens == [3, 4]
            assert skip_special_tokens is True
            return "Defence Research and Development Organisation"

    class FakeInputIds(list):
        @property
        def shape(self):
            return (1, len(self[0]))

    class FakeModel:
        device = "cpu"

        def generate(self, *, input_ids, max_new_tokens, do_sample, pad_token_id):
            assert input_ids == [[1, 2]]
            assert max_new_tokens == 256
            assert do_sample is False
            assert pad_token_id == 0
            return [[1, 2, 3, 4]]

    assert (
        generate_response(FakeModel(), FakeTokenizer(), "What does DRDO stand for?")
        == "Defence Research and Development Organisation"
    )
