# Terminus 1

[![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/varun29-git/terminus-1/blob/main/notebooks/terminus1_quickstart.ipynb)
[![Live Demo](https://img.shields.io/badge/%F0%9F%A4%97%20Live%20Demo-Terminus%201-yellow)](https://huggingface.co/spaces/Salvor-Hardin/Terminus-1)
[![GGUF](https://img.shields.io/badge/%F0%9F%A4%97%20GGUF-Terminus--1--GGUF-blue)](https://huggingface.co/compactintelligence-ai/Terminus-1-GGUF)
[![Ollama](https://img.shields.io/badge/Ollama-Compact%20Intelligence-black)](https://ollama.com/compactintelligence/terminus-1)

**Try it now:** [Live Demo Space](https://huggingface.co/spaces/Salvor-Hardin/Terminus-1) · [Open in Colab (CPU, no GPU)](https://colab.research.google.com/github/varun29-git/terminus-1/blob/main/notebooks/terminus1_quickstart.ipynb) · `ollama run compactintelligence/terminus-1 --think=false`

**Terminus 1** is a 1.57B dense multilingual language model developed by
**Compact Intelligence**. It supports **English + 7 Indian languages**
(Hindi, Bengali, Tamil, Telugu, Marathi, Gujarati, Kannada), with a
hybrid sliding/full attention stack and a rebuilt 65,536-token vocabulary
(from 131,072 in the base model; 44,224 pieces kept, 21,312 new).

This repository is the **release home**: model card, quickstarts, integration
configs, demos, and validation evidence. The weights live on Hugging Face.

## Choose a download

| Device or task | Recommended starting point |
|---|---|
| Windows, Linux or Mac desktop | [GGUF Q4_K_M in LM Studio](quickstarts/lmstudio.md) |
| Ollama | `ollama run compactintelligence/terminus-1 --think=false` |
| Apple Silicon with Python | [MLX 4-bit setup](integrations/mlx/README.md) |
| Android | [Compact Intelligence app](https://compactintelligence.in/terminus) |
| Base model for adaptation | [Terminus 1 Base](quickstarts/base.md) |
| Assistant BF16 weights | [Pinned Transformers setup](quickstarts/README.md) |
| Try before downloading | [Live chat](https://huggingface.co/spaces/Salvor-Hardin/Terminus-1) |

Start desktop chat with an 8,192-token context and increase it when memory
allows. The model's maximum positional limit is larger than its 32K training
length. The GGUF includes the prompt template. Use the runtime's native chat
and thinking controls.

[Run the multilingual document and order examples](examples/README.md).

## Downloads and links

| | |
|---|---|
| **Live Demo Space** | https://huggingface.co/spaces/Salvor-Hardin/Terminus-1 |
| **GGUF (Q4_0, Q4_K_M, Q8_0)** | https://huggingface.co/compactintelligence-ai/Terminus-1-GGUF |
| **Weights (BF16)** | https://huggingface.co/compactintelligence-ai/Terminus-1 |
| **MLX (Apple Silicon, BF16)** | https://huggingface.co/compactintelligence-ai/Terminus-1-MLX |
| **MLX 4-bit** | https://huggingface.co/compactintelligence-ai/Terminus-1-MLX-4bit |
| **MLX 8-bit** | https://huggingface.co/compactintelligence-ai/Terminus-1-MLX-8bit |
| **ONNX** | https://huggingface.co/compactintelligence-ai/Terminus-1-ONNX |
| **Ollama** | https://ollama.com/compactintelligence/terminus-1 |
| **LM Studio** | https://lmstudio.ai/hobermallow/terminus-1 |
| **Colab (CPU quickstart)** | https://colab.research.google.com/github/varun29-git/terminus-1/blob/main/notebooks/terminus1_quickstart.ipynb |
| **Research release / blog** | https://compactintelligence.in/blog/terminus-1 |
| **Website** | https://compactintelligence.in |
| **License** | Compact Open Model License v1.0: free for research, and free commercially below USD 1M annual revenue |

## Model at a glance

| Property | Value |
|---|---|
| Architecture | `Spark2_5ForCausalLM` |
| Base model | Spark-X2.5-1.7B |
| Parameters | 1.57B |
| Hidden size | 2,048 |
| Layers | 28 (hybrid sliding/full attention) |
| Attention heads | 8 (2 KV heads) |
| Head dim | 256 |
| Vocabulary | 65,536 (rebuilt from 131,072; 44,224 kept, 21,312 new) |
| Context | up to 1,048,576 positions (trained at 32k) |
| Precision | BF16 |
| Languages | English + 7 Indian languages (Hindi, Bengali, Tamil, Telugu, Marathi, Gujarati, Kannada) |

## Benchmarks

Full-set, greedy, with the caps shown. Thinking uses `reasoning_effort=high`.
Thinking-high comparisons are not matched for inference compute.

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

With thinking high, Terminus 1 scores **Indic-ARC 84.0** (vs 68.9 for Krutrim-2 12B and 65.2 for Param2 17B), **Indic-MMLU-Pro 45.6** (vs 29.0 and 22.6) and **English MMLU 65.5**.

These are internal measurements on the released checkpoint. They are not
directly comparable to third-party leaderboard numbers, which use different
prompts, caps, and answer parsers.

### Tokenizer efficiency

Belebele token-count change vs the base Spark-X2.5-1.7B tokenizer:

| Language | Token change |
|---|---:|
| Telugu | −41.9% |
| Tamil | −34.2% |
| Kannada | −32.2% |
| Marathi | −28.7% |
| Bengali | −28.6% |
| Gujarati | −27.0% |
| Hindi | −24.7% |
| English | +0.9% |

## Quickstart

### Ollama

```bash
ollama run compactintelligence/terminus-1 --think=false
```

### llama.cpp (b10829 or newer)

```bash
llama-cli -hf compactintelligence-ai/Terminus-1-GGUF:Q4_K_M
# or with a downloaded file:
./build/bin/llama-cli -m Terminus-1-Q4_K_M.gguf -st -p "Who are you?" -n 128
```

### Hugging Face (transformers)

Terminus 1 needs **`transformers==5.19.0`**: 4.x cannot load the tokenizer and 5.27.x generates garbage.

```bash
pip install "transformers==5.19.0" torch accelerate safetensors
```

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

### MLX (Apple Silicon)

Pick a build: [Terminus-1-MLX](https://huggingface.co/compactintelligence-ai/Terminus-1-MLX) (BF16),
[Terminus-1-MLX-4bit](https://huggingface.co/compactintelligence-ai/Terminus-1-MLX-4bit) or
[Terminus-1-MLX-8bit](https://huggingface.co/compactintelligence-ai/Terminus-1-MLX-8bit).

```bash
pip install -U mlx-lm
mlx_lm.generate --model compactintelligence-ai/Terminus-1-MLX-4bit \
  --prompt "Who are you?" --max-tokens 128
```

### LM Studio

Find it at [lmstudio.ai/hobermallow/terminus-1](https://lmstudio.ai/hobermallow/terminus-1), or copy
`Terminus-1-Q4_K_M.gguf` to `~/.lmstudio/models/compactintelligence/terminus-1/` and refresh.

### Unsloth

```python
from unsloth import FastLanguageModel
model, tok = FastLanguageModel.from_pretrained(
    "compactintelligence-ai/Terminus-1",
    max_seq_length=2048, load_in_4bit=True, trust_remote_code=True)
```

### Colab (CPU, no GPU)

[![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/varun29-git/terminus-1/blob/main/notebooks/terminus1_quickstart.ipynb)
Runs the 1.30 GB Q4_K_M GGUF with llama.cpp on CPU, in about three minutes.
A transformers version for GPU runtimes is in [`colab_quickstart.ipynb`](colab_quickstart.ipynb).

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
| ONNX | `integrations/onnx/` |

## GGUF variants

Available in [Terminus-1-GGUF](https://huggingface.co/compactintelligence-ai/Terminus-1-GGUF):

| File | Size | Use |
|---|---:|---|
| `Terminus-1-Q4_0.gguf` | 1.22 GB | smallest, fastest |
| `Terminus-1-Q4_K_M.gguf` | 1.30 GB | **recommended** |
| `Terminus-1-Q8_0.gguf` | 1.94 GB | near-lossless |

Q4_K_M runs at about **22 tok/s on 4 Xeon CPU threads** (llama-bench 22.3 ± 0.70) with 248 tok/s prompt processing.

The GGUF files embed the chat template, so llama.cpp-family runtimes pick up
the `<|System|>…<|User|>…<|Bot|>` format automatically.

## Identity

Terminus 1 identifies itself as:

> I'm Terminus 1, an AI assistant developed by Compact Intelligence.

This holds in English and all 7 Indian languages, in both thinking and
non-thinking modes.

## Validation

See [`VALIDATION.md`](VALIDATION.md) for the verified runtimes and the exact
commands used.

## Limitations

- Not a production safety system; verify important answers.
- Knowledge cutoff applies; current facts may be wrong.
- Trained at 32k; longer positions are extrapolated and not validated.
- Indic coverage is uneven across the 7 Indian languages.
- Tool use and agentic behavior are not part of this release's validated scope.

## License

[Compact Open Model License v1.0](LICENSE): free for research, and free commercially below USD 1M annual revenue, subject to the license terms.

## Citation

```bibtex
@misc{compactintelligence2026terminus1,
  author = {{Compact Intelligence}},
  title  = {Terminus 1: More Capability from a Compact Model},
  year   = {2026},
  url    = {https://compactintelligence.in/blog/terminus-1}
}
```


### Building additional GGUF quantizations

The rebuilt Terminus vocabulary needs explicit recognition by the GGUF converter. See the [verified conversion helper and guide](integrations/llama-cpp/README.md) for the tokenizer-class compatibility repair and Spark pre-tokenizer mapping. The vocabulary and model weights are preserved.
