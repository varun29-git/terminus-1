# Terminus 1 Base

[Terminus 1 Base](https://huggingface.co/compactintelligence-ai/Terminus-1-Base)
is a 1.57B parameter continual-pretraining snapshot with a 65,536-token
vocabulary for English and seven Indian languages. It comes from `final_b3`,
update 720, with a trainer counter of 58,198,737,564 tokens.

Use it for text continuation, multilingual adaptation and subsequent
fine-tuning. The [Terminus 1 assistant](https://huggingface.co/compactintelligence-ai/Terminus-1)
is the instruction-following chat release.

```sh
python3 -m venv .venv
source .venv/bin/activate
pip install "transformers==5.19.0" torch accelerate safetensors
```

```python
import torch
from transformers import AutoModelForCausalLM, AutoTokenizer

repo = "compactintelligence-ai/Terminus-1-Base"
tokenizer = AutoTokenizer.from_pretrained(repo, trust_remote_code=True)
model = AutoModelForCausalLM.from_pretrained(
    repo, trust_remote_code=True, dtype=torch.bfloat16, device_map="auto",
)
inputs = tokenizer("भारत की राजधानी", return_tensors="pt").to(model.device)
with torch.inference_mode():
    output = model.generate(**inputs, max_new_tokens=64, do_sample=False)
print(tokenizer.decode(output[0], skip_special_tokens=True))
```

Review the custom runtime code before permitting its execution. Pin the exact
HF revision for reproducible adaptation and evaluation. Input and output
embeddings are shared in this checkpoint.

The SFT training record references a later update 1608 in the same CPT run.
This Base release exposes the recovered update-720 archive. Benchmarks for
this snapshot are pending. The model card and export receipt record its
identity, tokenizer and weight checksums, and license.

Full-weight loading, checksum and generation checks passed. Short greedy
continuations repeated text in both English and Hindi. This is a known
limitation of the released snapshot; capability benchmarks remain pending.
