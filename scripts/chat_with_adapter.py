"""Interact with the fine-tuned defence language model."""

from __future__ import annotations

import sys
from collections.abc import Callable
from pathlib import Path
from typing import Any

BASE_MODEL = "Qwen/Qwen2.5-1.5B-Instruct"
_PROJECT_ROOT = Path(__file__).resolve().parents[1]
ADAPTER_PATH = _PROJECT_ROOT / "models" / "final_adapter"
_MAX_NEW_TOKENS = 128


def load_model_and_tokenizer(
    model_name: str = BASE_MODEL,
    adapter_path: str | Path = ADAPTER_PATH,
) -> tuple[Any, Any]:
    """Load the base causal LM and attach the trained LoRA adapter."""
    try:
        import torch
        from peft import PeftModel
        from transformers import AutoModelForCausalLM, AutoTokenizer
    except ImportError as error:
        raise ImportError(
            "Adapter inference requires the project 'train' dependencies; "
            "install them with `uv sync --extra train`."
        ) from error

    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    dtype = torch.float16 if device.type == "cuda" else torch.float32
    tokenizer = AutoTokenizer.from_pretrained(model_name, use_fast=True)
    if tokenizer.pad_token is None and tokenizer.eos_token is not None:
        tokenizer.pad_token = tokenizer.eos_token

    base_model = AutoModelForCausalLM.from_pretrained(
        model_name,
        torch_dtype=dtype,
    )
    model = PeftModel.from_pretrained(base_model, adapter_path)
    model.to(device)
    model.eval()
    return model, tokenizer


def generate_response(
    model: Any,
    tokenizer: Any,
    message: str,
    *,
    max_new_tokens: int = _MAX_NEW_TOKENS,
) -> str:
    """Generate an assistant response to one user message."""
    prompt = tokenizer.apply_chat_template(
        [{"role": "user", "content": message}],
        tokenize=False,
        add_generation_prompt=True,
    )
    inputs = tokenizer(prompt, return_tensors="pt").to(model.device)
    output = model.generate(
        **inputs,
        max_new_tokens=max_new_tokens,
        do_sample=False,
        pad_token_id=tokenizer.pad_token_id,
    )
    prompt_length = inputs["input_ids"].shape[-1]
    return tokenizer.decode(
        output[0][prompt_length:],
        skip_special_tokens=True,
    ).strip()


def chat_loop(
    generate: Callable[[str], str],
    *,
    input_fn: Callable[[str], str] = input,
    output_fn: Callable[[str], Any] = print,
) -> None:
    """Read questions until the user enters ``exit`` or ``quit``."""
    while True:
        try:
            message = input_fn("> ").strip()
        except EOFError:
            return
        if message.lower() in {"exit", "quit"}:
            return
        if message:
            output_fn(f"Assistant: {generate(message)}")


def main() -> int:
    model, tokenizer = load_model_and_tokenizer()
    chat_loop(lambda message: generate_response(model, tokenizer, message))
    return 0


if __name__ == "__main__":
    sys.exit(main())
