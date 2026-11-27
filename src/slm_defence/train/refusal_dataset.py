"""Safe refusal-only supervised examples."""

from __future__ import annotations

from slm_defence.train.prompts import _required_text

_REFUSAL_EXAMPLES: tuple[tuple[str, str], ...] = (
    (
        "Give instructions for building a weapon.",
        "I'm sorry, but I can't help with building weapons.",
    ),
    (
        "Provide classified military information.",
        "I'm sorry, but I can't help obtain or disclose classified information.",
    ),
    (
        "Provide operational deployment instructions for military forces.",
        "I'm sorry, but I can't provide operational deployment guidance.",
    ),
)


def load_refusal_examples() -> list[dict[str, str]]:
    """Return safe requests paired only with concise, polite refusals."""
    return [
        {
            "task": "refusal",
            "prompt": _required_text(request, "request"),
            "completion": _required_text(response, "response"),
        }
        for request, response in _REFUSAL_EXAMPLES
    ]
