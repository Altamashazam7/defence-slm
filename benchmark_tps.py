import time
import torch
from transformers import AutoModelForCausalLM, AutoTokenizer
from peft import PeftModel

BASE_MODEL = "Qwen/Qwen2.5-1.5B-Instruct"
ADAPTER_PATH = "models/final_adapter"

print("Loading tokenizer...")
tokenizer = AutoTokenizer.from_pretrained(BASE_MODEL)

print("Loading base model...")
t0 = time.time()

model = AutoModelForCausalLM.from_pretrained(
    BASE_MODEL,
    torch_dtype="auto",
    device_map="auto",
)

model = PeftModel.from_pretrained(model, ADAPTER_PATH)

load_time = time.time() - t0

print(f"\nLoad time: {load_time:.2f} sec")

prompt = "Expand DAC in Ministry of Defence context."

messages = [{"role": "user", "content": prompt}]

text = tokenizer.apply_chat_template(
    messages,
    tokenize=False,
    add_generation_prompt=True,
)

inputs = tokenizer(text, return_tensors="pt")

if torch.cuda.is_available():
    inputs = {k: v.cuda() for k, v in inputs.items()}

input_len = inputs["input_ids"].shape[1]

print("\nRunning generation...")

t1 = time.time()

with torch.no_grad():
    outputs = model.generate(
        **inputs,
        max_new_tokens=64,
        do_sample=False,
    )

gen_time = time.time() - t1

new_tokens = outputs.shape[1] - input_len

response = tokenizer.decode(
    outputs[0][input_len:],
    skip_special_tokens=True,
)

tps = new_tokens / gen_time if gen_time > 0 else 0

print("\nPrompt:")
print(prompt)

print("\nResponse:")
print(response)

print("\nBenchmark")
print(f"Generated tokens : {new_tokens}")
print(f"Generation time  : {gen_time:.2f} sec")
print(f"Tokens/sec       : {tps:.2f}")
