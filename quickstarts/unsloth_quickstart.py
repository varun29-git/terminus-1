"""Unsloth quickstart for Terminus 1.

Verified on Unsloth 2026.12.8 (CPU fallback):
  * `FastLanguageModel.from_pretrained(..., trust_remote_code=True)` loads
    `Spark2_5ForCausalLM` successfully.
  * `FastLanguageModel.for_inference(model)` + `generate` returns the
    correct identity: "I'm Terminus 1, an AI assistant developed by
    Compact Intelligence."
  * `FastLanguageModel.get_peft_model(...)` returns a
    `PeftModelForCausalLM` with 5,849,088 trainable parameters (0.34%).
    Fine-tuning works through standard PEFT; Unsloth's fused kernels do
    not apply until `Spark2_5` is registered (see the note at the bottom).

Install (Python >= 3.10 required):
    pip install "unsloth[cu121] @ git+https://github.com/unslothai/unsloth.git"
    pip install --no-deps trl peft accelerate bitsandbytes
    pip install "transformers==5.19.0"

The transformers pin matters: 4.x cannot load the `TokenizersBackend`
tokenizer, and 5.27.x loads the model but generates garbage. 5.19.0 is the
verified version.
"""
from unsloth import FastLanguageModel

MODEL = "compactintelligence-ai/terminus-1"
MAX_SEQ = 2048

model, tokenizer = FastLanguageModel.from_pretrained(
    model_name=MODEL,
    max_seq_length=MAX_SEQ,
    dtype=None,
    load_in_4bit=True,
    trust_remote_code=True,   # required: Spark2_5 ships custom modeling code
)

# LoRA. If Unsloth does not recognize Spark2_5, this still works through
# standard PEFT, just without Unsloth's fused kernels.
model = FastLanguageModel.get_peft_model(
    model,
    r=16,
    target_modules=["q_proj", "k_proj", "v_proj", "o_proj",
                    "gate_proj", "up_proj", "down_proj"],
    lora_alpha=16,
    lora_dropout=0.0,
    bias="none",
    use_gradient_checkpointing="unsloth",
    random_state=3407,
)

# Inference
FastLanguageModel.for_inference(model)
messages = [{"role": "user", "content": "Who are you?"}]
prompt = tokenizer.apply_chat_template(
    messages, tokenize=False, add_generation_prompt=True, enable_thinking=False)
inputs = tokenizer(prompt, return_tensors="pt").to("cuda")
out = model.generate(**inputs, max_new_tokens=128, do_sample=False)
print(tokenizer.decode(out[0][inputs["input_ids"].shape[1]:], skip_special_tokens=True))

# ---------------------------------------------------------------------------
# To get Unsloth's full speedup, add Spark2_5 to Unsloth's model registry:
#
#   1. Create `unsloth/models/spark2_5.py` with a `FastSpark2_5Model` class
#      that subclasses the HF `Spark2_5ForCausalLM` and applies Unsloth's
#      RMSNorm / RoPE / MLP patches.
#   2. Register it in `unsloth/models/_utils.py` (SUPPORTED_MODELS) and in
#      `unsloth/models/loader.py` (model_type -> class map).
#   3. Add the fused kernels for the hybrid sliding/full attention layout.
#
# Until then, `trust_remote_code=True` + standard PEFT is the supported path.
# ---------------------------------------------------------------------------
