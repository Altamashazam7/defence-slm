"""QLoRA preparation helpers. Importing this module never starts training."""

from __future__ import annotations

import logging
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Any

from slm_defence.train.dataset import TrainingExample, load_combined_dataset

BASE_MODEL = "Qwen/Qwen2.5-1.5B-Instruct"
_PROJECT_ROOT = Path(__file__).resolve().parents[3]
_DEBUG_LOG = _PROJECT_ROOT / "docs" / "DEBUG_LOG.md"
_LOGGER = logging.getLogger(__name__)


@dataclass(frozen=True)
class PreparedQLoRATraining:
    """Loaded model and data ready for an explicit downstream training call."""

    model: Any
    tokenizer: Any
    dataset: Any
    training_args: Any
    trainer: Any
    run_dir: Path


def create_run_directory(runs_dir: str | Path | None = None) -> Path:
    """Create a unique ``runs/<timestamp>/`` directory and log file."""
    root = Path(runs_dir) if runs_dir is not None else _PROJECT_ROOT / "runs"
    run_dir = root / datetime.now().astimezone().strftime("%Y%m%d_%H%M%S_%f")
    run_dir.mkdir(parents=True, exist_ok=False)

    handler = logging.FileHandler(run_dir / "training.log", encoding="utf-8")
    handler.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(message)s"))
    _LOGGER.addHandler(handler)
    _LOGGER.setLevel(logging.INFO)
    _LOGGER.info("Created QLoRA preparation run directory: %s", run_dir)
    return run_dir


def check_dataset_not_empty(
    dataset: Sequence[Any],
    *,
    debug_log_path: str | Path = _DEBUG_LOG,
) -> None:
    """Raise and append a debug finding when the dataset has no rows."""
    if len(dataset) == 0:
        _fail_sanity_check(
            "check_dataset_not_empty",
            "Training dataset contains no examples.",
            debug_log_path,
        )


def check_chat_template(
    tokenizer: Any,
    *,
    debug_log_path: str | Path = _DEBUG_LOG,
) -> None:
    """Verify that the tokenizer can render a minimal user/assistant chat."""
    try:
        if not getattr(tokenizer, "chat_template", None):
            raise ValueError("tokenizer has no chat template")
        rendered = tokenizer.apply_chat_template(
            [{"role": "user", "content": "sanity check"}],
            tokenize=False,
            add_generation_prompt=True,
        )
        if not isinstance(rendered, str) or not rendered.strip():
            raise ValueError("chat template returned empty or non-text output")
    except (AttributeError, KeyError, RuntimeError, TypeError, ValueError) as error:
        _fail_sanity_check("check_chat_template", str(error), debug_log_path)


def check_label_masking(
    dataset: Sequence[Mapping[str, Any]],
    *,
    debug_log_path: str | Path = _DEBUG_LOG,
) -> None:
    """Verify labels align with tokens and mask prompt tokens with ``-100``."""
    try:
        if len(dataset) == 0:
            raise ValueError("tokenized dataset contains no examples")
        example = dataset[0]
        input_ids = example.get("input_ids")
        labels = example.get("labels")
        if input_ids is None or labels is None:
            raise ValueError("example must contain input_ids and labels")
        if len(input_ids) != len(labels):
            raise ValueError("input_ids and labels must have equal lengths")
        if -100 not in labels:
            raise ValueError("prompt tokens are not masked with -100")
        if not any(label != -100 for label in labels):
            raise ValueError("example has no supervised completion tokens")
    except (
        AttributeError,
        IndexError,
        KeyError,
        TypeError,
        ValueError,
    ) as error:
        _fail_sanity_check("check_label_masking", str(error), debug_log_path)


def load_model_and_tokenizer(
    model_name: str = BASE_MODEL,
    *,
    use_4bit: bool = True,
) -> tuple[Any, Any]:
    """Load the causal LM in 4-bit and attach a QLoRA adapter configuration."""
    try:
        import torch
        from peft import LoraConfig, get_peft_model, prepare_model_for_kbit_training
        from transformers import (
            AutoModelForCausalLM,
            AutoTokenizer,
            BitsAndBytesConfig,
        )
    except ImportError as error:
        raise ImportError(
            "Training dependencies are missing; install the project with "
            "the 'train' extra."
        ) from error

    if use_4bit and not torch.cuda.is_available():
        raise RuntimeError("4-bit QLoRA requires a CUDA-enabled runtime.")

    cuda_available = torch.cuda.is_available()
    bf16_supported = cuda_available and torch.cuda.is_bf16_supported()
    if bf16_supported:
        compute_dtype = torch.bfloat16
    elif cuda_available:
        compute_dtype = torch.float16
    else:
        compute_dtype = torch.float32
    quantization_config = (
        BitsAndBytesConfig(
            load_in_4bit=True,
            bnb_4bit_quant_type="nf4",
            bnb_4bit_use_double_quant=True,
            bnb_4bit_compute_dtype=compute_dtype,
        )
        if use_4bit
        else None
    )
    tokenizer = AutoTokenizer.from_pretrained(model_name, use_fast=True)
    if tokenizer.pad_token is None:
        tokenizer.pad_token = tokenizer.eos_token
    model = AutoModelForCausalLM.from_pretrained(
        model_name,
        quantization_config=quantization_config,
        torch_dtype=compute_dtype,
        device_map="auto" if use_4bit else None,
    )

    if use_4bit:
        model = prepare_model_for_kbit_training(model)
    model = get_peft_model(
        model,
        LoraConfig(
            r=16,
            lora_alpha=32,
            lora_dropout=0.05,
            bias="none",
            task_type="CAUSAL_LM",
            target_modules=[
                "q_proj",
                "k_proj",
                "v_proj",
                "o_proj",
                "gate_proj",
                "up_proj",
                "down_proj",
            ],
        ),
    )
    return model, tokenizer


def tokenize_training_examples(
    examples: Sequence[TrainingExample],
    tokenizer: Any,
) -> list[dict[str, list[int]]]:
    """Render conversations and mask user/prompt tokens from the loss."""
    tokenized: list[dict[str, list[int]]] = []
    for example in examples:
        prompt_messages = [{"role": "user", "content": example["prompt"]}]
        complete_messages = prompt_messages + [
            {"role": "assistant", "content": example["completion"]}
        ]
        prompt_ids = tokenizer.apply_chat_template(
            prompt_messages,
            tokenize=True,
            add_generation_prompt=True,
        )
        input_ids = tokenizer.apply_chat_template(
            complete_messages,
            tokenize=True,
            add_generation_prompt=False,
        )
        if input_ids[: len(prompt_ids)] != prompt_ids:
            raise ValueError(
                "chat template does not preserve the prompt as a prefix; "
                "cannot safely mask completion labels"
            )
        labels = [-100] * len(prompt_ids) + input_ids[len(prompt_ids) :]
        tokenized.append(
            {
                "input_ids": list(input_ids),
                "attention_mask": [1] * len(input_ids),
                "labels": list(labels),
            }
        )
    return tokenized


def prepare_qlora_training(
    *,
    task1_path: str | Path | None = _PROJECT_ROOT
    / "data"
    / "interim"
    / "task1_contexts.csv",
    task2_path: str | Path | None = _PROJECT_ROOT
    / "data"
    / "interim"
    / "task2_passages.csv",
    runs_dir: str | Path | None = None,
    model_name: str = BASE_MODEL,
) -> PreparedQLoRATraining:
    """Prepare a QLoRA model, dataset, and arguments; never call ``train``."""
    run_dir = create_run_directory(runs_dir)
    examples = load_combined_dataset(task1_path, task2_path)
    check_dataset_not_empty(examples)

    try:
        import torch
        from datasets import Dataset
        from trl import SFTConfig, SFTTrainer
    except ImportError as error:
        raise ImportError(
            "Training dependencies are missing; install the project with "
            "the 'train' extra."
        ) from error

    cuda_available = torch.cuda.is_available()
    bf16_supported = cuda_available and torch.cuda.is_bf16_supported()
    model, tokenizer = load_model_and_tokenizer(model_name)
    check_chat_template(tokenizer)
    tokenized_examples = tokenize_training_examples(examples, tokenizer)
    check_label_masking(tokenized_examples)

    train_dataset = Dataset.from_list(
        [
            {
                "prompt": [{"role": "user", "content": example["prompt"]}],
                "completion": [{"role": "assistant", "content": example["completion"]}],
            }
            for example in examples
        ]
    )
    training_args = SFTConfig(
        output_dir=str(run_dir),
        logging_dir=str(run_dir),
        logging_strategy="steps",
        logging_steps=10,
        save_strategy="steps",
        save_steps=100,
        per_device_train_batch_size=1,
        gradient_accumulation_steps=8,
        num_train_epochs=1,
        learning_rate=2e-4,
        fp16=cuda_available and not bf16_supported,
        bf16=bf16_supported,
        optim="paged_adamw_8bit",
        completion_only_loss=True,
        report_to="none",
    )
    trainer = SFTTrainer(
        model=model,
        args=training_args,
        train_dataset=train_dataset,
        processing_class=tokenizer,
    )
    _LOGGER.info("Prepared %d supervised examples.", len(train_dataset))
    return PreparedQLoRATraining(
        model=model,
        tokenizer=tokenizer,
        dataset=train_dataset,
        training_args=training_args,
        trainer=trainer,
        run_dir=run_dir,
    )


def _fail_sanity_check(
    check_name: str,
    message: str,
    debug_log_path: str | Path,
) -> None:
    """Append a failed sanity check to the project debug log, then raise."""
    log_path = Path(debug_log_path)
    log_path.parent.mkdir(parents=True, exist_ok=True)
    timestamp = datetime.now().astimezone().isoformat(timespec="seconds")
    with log_path.open("a", encoding="utf-8") as output_file:
        output_file.write(
            f"\n## Training sanity check failure: {check_name}\n\n"
            f"- Time: {timestamp}\n"
            f"- Finding: {message}\n"
        )
    raise ValueError(f"{check_name} failed: {message}")
