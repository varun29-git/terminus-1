---
language:
  - en
  - hi
  - bn
  - ta
  - te
  - mr
  - gu
  - kn
  - ml
license: apache-2.0
library_name: transformers
tags:
  - terminus
  - compact-intelligence
  - indic
  - multilingual
  - reasoning
  - text-generation
pipeline_tag: text-generation
---

# Terminus 1

**Terminus 1** is a 1.7B dense multilingual language model developed by **Compact Intelligence**. It is trained for English and eight Indic languages (Hindi, Bengali, Tamil, Telugu, Marathi, Gujarati, Kannada, Malayalam), with a hybrid sliding/full attention stack and a 65,536-token vocabulary.

## Model details

| Property | Value |
|---|---|
| Developer | Compact Intelligence |
| Architecture | `Spark2_5ForCausalLM` |
| Parameters | 1.71 B |
| Hidden size | 2,048 |
| Layers | 28 (hybrid sliding/full attention) |
| Attention heads | 8 (2 KV heads) |
| Head dim | 256 |
| Intermediate size | 6,656 |
| Vocabulary | 65,536 |
| Context | up to 1,048,576 positions (trained at 32k) |
| Sliding window | 512 |
| Precision | BF16 |
| Languages | English + Hindi, Bengali, Tamil, Telugu, Marathi, Gujarati, Kannada, Malayalam |

## Benchmarks

Scores are full-set, greedy, with the caps shown. Thinking uses `reasoning_effort=high`.

| Benchmark | Non-thinking (1k) | Thinking (8k / 32k GSM8K) |
|---|---:|---:|
| MILU | 44.4 | 53.7 |
| Indic-MMLU-Pro | 33.2 | 44.8 |
| Indic-ARC-Challenge | 67.1 | 83.6 |
| Belebele | 66.1 | 74.8 |
| English MMLU | 61.1 | 64.6 |
| Indic-GSM8K | 65.1 | 69.1 |

These are internal measurements on the released checkpoint. They are not directly comparable to third-party leaderboard numbers, which use different prompts, caps, and answer parsers.

## Usage

The model ships with self-contained custom code. Load it with `trust_remote_code=True` and pin a revision for production.

```python
from transformers import AutoModelForCausalLM, AutoTokenizer

model_id = "REPO_ID"
tok = AutoTokenizer.from_pretrained(model_id, trust_remote_code=True)
model = AutoModelForCausalLM.from_pretrained(
    model_id, trust_remote_code=True, dtype="bfloat16", device_map="auto")

messages = [{"role": "user", "content": "Who are you?"}]
prompt = tok.apply_chat_template(
    messages, tokenize=False, add_generation_prompt=True, enable_thinking=False)
inputs = tok(prompt, return_tensors="pt").to(model.device)
out = model.generate(**inputs, max_new_tokens=256, do_sample=False)
print(tok.decode(out[0][inputs["input_ids"].shape[1]:], skip_special_tokens=True))
```

For thinking mode, pass `enable_thinking=True` and `reasoning_effort="high"` to `apply_chat_template`.

## Identity

Terminus 1 identifies itself as:

> I'm Terminus 1, an AI assistant developed by Compact Intelligence.

This holds in English and all eight Indic languages, in both thinking and non-thinking modes.

## Limitations

- **Not a production safety system.** The model can produce incorrect, biased, or unsafe content. Verify important answers.
- **Knowledge cutoff.** Current facts may be wrong or outdated.
- **Long context.** Trained at 32k; positions beyond that are extrapolated and not validated.
- **Benchmark caps.** The reported scores use fixed generation caps; longer generations may change results.
- **Indic coverage.** The eight supported languages are not equally represented; low-resource languages are weaker.
- **No tool use or agentic guarantees.** Tool-calling and agentic behavior are not part of this release's validated scope.

## License

Apache 2.0. See `LICENSE`.

## Citation

```bibtex
@misc{terminus1_2026,
  title  = {Terminus 1},
  author = {Compact Intelligence},
  year   = {2026},
  note   = {1.7B dense multilingual model}
}
```
