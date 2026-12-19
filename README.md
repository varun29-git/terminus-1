# Terminus 1

**Terminus 1** is a 1.7B dense multilingual language model developed by
**Compact Intelligence**. It is trained for English and eight Indic languages
(Hindi, Bengali, Tamil, Telugu, Marathi, Gujarati, Kannada, Malayalam), with a
hybrid sliding/full attention stack and a 65,536-token vocabulary.

This repository is the **release home**: model card, quickstarts, integration
configs, demos, and validation evidence. The weights live on Hugging Face.

| | |
|---|---|
| **Weights (BF16)** | https://huggingface.co/compactintelligence-ai/Terminus-1 |
| **GGUF** | https://huggingface.co/compactintelligence-ai/Terminus-1-GGUF |
| **MLX (Apple Silicon)** | https://huggingface.co/compactintelligence-ai/Terminus-1-MLX |
| **License** | Compact Open Model License v1.0 |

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

| Benchmark | Non-thinking | Thinking high |
|---|---:|---:|
| MILU | 45.9 | 55.3 |
| Indic-MMLU-Pro | 34.7 | 45.6 |
| Indic-ARC-Challenge | 68.0 | 84.0 |
| Belebele | 65.9 | 74.2 |
| English MMLU | 63.1 | 65.5 |
| Indic-GSM8K | 67.7 | 76.0 |
| GSM8K | 72.78 | 83.02 |
| IFEval (strict) | 68.39 | 73.75 |
| Indic-HumanEval | 45.47 | 60.54 |

These are internal measurements on the released checkpoint. They are not
directly comparable to third-party leaderboard numbers, which use different
prompts, caps, and answer parsers.

## Quickstart

### Hugging Face (transformers)

```python
from transformers import AutoModelForCausalLM, AutoTokenizer

model_id = "compactintelligence-ai/Terminus-1"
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
ollama run hf.co/compactintelligence-ai/Terminus-1-GGUF:Q4_K_M
```

### llama.cpp

```bash
./build/bin/llama-cli -m Terminus-1-Q4_K_M.gguf -st -p "Who are you?" -n 128
```

### LM Studio

Copy `Terminus-1-Q4_K_M.gguf` to
`~/.lmstudio/models/compactintelligence/terminus-1/` and refresh.

### MLX (Apple Silicon)

```bash
pip install mlx mlx-lm
cp integrations/mlx/spark2_5.py \
  "$(python -c 'import mlx_lm, os; print(os.path.dirname(mlx_lm.__file__))')/models/"
mlx_lm.generate --model compactintelligence-ai/Terminus-1-MLX \
  --prompt "Who are you?" --max-tokens 128
```

### Unsloth

```python
from unsloth import FastLanguageModel
model, tok = FastLanguageModel.from_pretrained(
    "compactintelligence-ai/Terminus-1",
    max_seq_length=2048, load_in_4bit=True, trust_remote_code=True)
```

See [`quickstarts/`](quickstarts/) for the full set: llama.cpp, Ollama,
LM Studio, Jan, KoboldCpp, llamafile, GPT4All, Open WebUI, transformers,
vLLM, llama-cpp-python, and Unsloth.

## Integrations

See [`integrations/`](integrations/) for configs and submission docs:

| Integration | Path |
|---|---|
| MLX model file | `integrations/mlx/` |
| Axolotl LoRA | `integrations/axolotl/` |
| LLaMA-Factory LoRA | `integrations/llama-factory/` |
| OpenCode | `integrations/opencode/` |
| Continue.dev | `integrations/continue/` |
| Cline / Roo / Aider | `integrations/cline/` |
| LM Studio catalog | `integrations/lmstudio/` |
| OpenRouter | `integrations/openrouter/` |
| Leaderboards | `integrations/leaderboards/` |
| Docker Model Runner | `integrations/docker-model-runner/` |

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

[Compact Open Model License v1.0](LICENSE). Commercial use is free below
USD 1 million in consolidated annual revenue, subject to the license terms.

## Citation

```bibtex
@misc{compactintelligence2026terminus1,
  author = {{Compact Intelligence}},
  title  = {Terminus 1: More Capability from a Compact Model},
  year   = {2026},
  url    = {https://compactintelligence.in/blog/terminus-1}
}
```

## Run on CPU in Colab (no GPU)
[![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/varun29-git/terminus-1/blob/main/notebooks/terminus1_quickstart.ipynb)
Runs the 1.30 GB Q4_K_M GGUF with llama.cpp on CPU, in about three minutes.
