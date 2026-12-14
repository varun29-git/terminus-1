# Terminus 1

**Terminus 1** is a 1.7B dense multilingual language model developed by
**Compact Intelligence**. It is trained for English and eight Indic languages
(Hindi, Bengali, Tamil, Telugu, Marathi, Gujarati, Kannada, Malayalam), with a
hybrid sliding/full attention stack and a 65,536-token vocabulary.

This repository is the **release home**: model card, quickstarts, GGUF
metadata, demos, and validation evidence. The weights live on Hugging Face.

| | |
|---|---|
| **Weights** | https://huggingface.co/compactintelligence-ai/terminus-1 |
| **Demo** | https://huggingface.co/spaces/compactintelligence-ai/terminus-1 |
| **License** | Apache 2.0 |

## Model at a glance

| Property | Value |
|---|---|
| Architecture | `Spark2_5ForCausalLM` |
| Parameters | 1.71 B |
| Hidden size | 2,048 |
| Layers | 28 (hybrid sliding/full attention) |
| Attention heads | 8 (2 KV heads) |
| Head dim | 256 |
| Vocabulary | 65,536 |
| Context | up to 1,048,576 positions (trained at 32k) |
| Precision | BF16 |
| Languages | English + 8 Indic |

## Benchmarks

Full-set, greedy, with the caps shown. Thinking uses `reasoning_effort=high`.

| Benchmark | Non-thinking (1k) | Thinking (8k / 32k GSM8K) |
|---|---:|---:|
| MILU | 44.4 | 53.7 |
| Indic-MMLU-Pro | 33.2 | 44.8 |
| Indic-ARC-Challenge | 67.1 | 83.6 |
| Belebele | 66.1 | 74.8 |
| English MMLU | 61.1 | 64.6 |
| Indic-GSM8K | 65.1 | 69.1 |

These are internal measurements on the released checkpoint. They are not
directly comparable to third-party leaderboard numbers, which use different
prompts, caps, and answer parsers.

## Quickstart

### Hugging Face (transformers)

```python
from transformers import AutoModelForCausalLM, AutoTokenizer

model_id = "compactintelligence-ai/terminus-1"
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

### Ollama

```bash
ollama run terminus-1 "Who are you?"
```

### llama.cpp

```bash
./build/bin/llama-cli -m Terminus-1-Q4_K_M.gguf -st -p "Who are you?" -n 128
```

### LM Studio

Copy `Terminus-1-Q4_K_M.gguf` to
`~/.lmstudio/models/compactintelligence/terminus-1/` and refresh.

### Unsloth

```python
from unsloth import FastLanguageModel
model, tok = FastLanguageModel.from_pretrained(
    "compactintelligence-ai/terminus-1",
    max_seq_length=2048, load_in_4bit=True, trust_remote_code=True)
```

See [`quickstarts/`](quickstarts/) for the full set: llama.cpp, Ollama,
LM Studio, Jan, KoboldCpp, llamafile, GPT4All, Open WebUI, transformers,
vLLM, llama-cpp-python, and Unsloth.

## GGUF variants

| File | Size | Use |
|---|---:|---|
| `Terminus-1-Q4_0.gguf` | 1.22 GB | smallest, fastest |
| `Terminus-1-Q4_K_M.gguf` | 1.30 GB | **recommended** |
| `Terminus-1-Q8_0.gguf` | 1.94 GB | near-lossless |
| `Terminus-1-BF16.gguf` | 3.42 GB | reference |

The GGUF files embed the chat template, so llama.cpp-family runtimes pick up
the `<|System|>…<|User|>…<|Bot|>` format automatically.

## Identity

Terminus 1 identifies itself as:

> I'm Terminus 1, an AI assistant developed by Compact Intelligence.

This holds in English and all eight Indic languages, in both thinking and
non-thinking modes.

## Validation

See [`VALIDATION.md`](VALIDATION.md) for the verified runtimes and the exact
commands used.

## Limitations

- Not a production safety system; verify important answers.
- Knowledge cutoff applies; current facts may be wrong.
- Trained at 32k; longer positions are extrapolated and not validated.
- Indic coverage is uneven across the eight languages.
- Tool use and agentic behavior are not part of this release's validated scope.

## License

Apache 2.0. See [`LICENSE`](LICENSE).

## Citation

```bibtex
@misc{terminus1_2026,
  title  = {Terminus 1},
  author = {Compact Intelligence},
  year   = {2026},
  note   = {1.7B dense multilingual model}
}
```
