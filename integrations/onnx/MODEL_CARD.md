---
license: other
license_name: compact-open-model-license-1.0
license_link: https://github.com/varun29-git/terminus-1/blob/main/LICENSE
language:
- en
- hi
- bn
- ta
- te
- kn
- mr
- gu
base_model: compactintelligence-ai/Terminus-1
tags:
- onnx
- terminus
- compact-intelligence
- indic
library_name: onnxruntime
---

# Terminus 1 — ONNX

ONNX export of [Terminus 1](https://huggingface.co/compactintelligence-ai/Terminus-1),
a 1.57B multilingual model from Compact Intelligence.

> **Try it now:** [Chat with Terminus 1](https://huggingface.co/spaces/Salvor-Hardin/Terminus-1)
> **Get it:** [Ollama](https://github.com/varun29-git/terminus-1/blob/main/quickstarts/ollama_library.md) · [LM Studio](https://lmstudio.ai/hobermallow/terminus-1) · [GGUF](https://huggingface.co/compactintelligence-ai/Terminus-1-GGUF) · [MLX](https://huggingface.co/compactintelligence-ai/Terminus-1-MLX) · [GitHub](https://github.com/varun29-git/terminus-1)

## What this is

A single forward pass:

```
input_ids  int64[batch, sequence]  ->  logits  float32[batch, sequence, 65536]
```

Batch and sequence axes are dynamic. There is **no KV cache**, so generation
through ONNX re-runs the full prefix at every step. For generation, use the
GGUF build (llama.cpp / Ollama) or the MLX build. This export exists for
ONNX Runtime, Transformers.js and WebLLM pipelines, and for int8 quantization.

## Why a custom export

Terminus 1 uses the `Spark2_5ForCausalLM` architecture, which `optimum` does
not know. transformers 5.x's masking utilities also emit graphs that ONNX
Runtime refuses to execute (a dynamic `Reshape` whose shape contains a zero).
The export script reimplements the forward pass with plain ops — explicit
causal and sliding-window masks built from `arange` comparisons — and reuses
the checkpoint weights unchanged.

## Verification

Checked against the PyTorch reference on the same input:

```
max abs diff: 0.001348   mean: 0.000113
argmax match: 100.00%
```

The residual difference is float32 accumulation order, not a modelling change.

## Files

| File | Size | Notes |
|---|---:|---|
| `model.onnx` | 663 KB | graph |
| `model.onnx.data` | 6.8 GB | float32 weights, one external-data file |

## Usage

```python
import numpy as np
import onnxruntime as ort
from transformers import AutoTokenizer

tok = AutoTokenizer.from_pretrained("compactintelligence-ai/Terminus-1", trust_remote_code=True)
sess = ort.InferenceSession("model.onnx", providers=["CPUExecutionProvider"])

ids = tok("Who are you?", return_tensors="np")["input_ids"].astype(np.int64)
logits = sess.run(None, {"input_ids": ids})[0]
print(logits.shape)  # (1, seq, 65536)
```

## Architecture

| | |
|---|---|
| Parameters | 1.57B |
| Layers | 28 (7 × [3 sliding-window, 1 full attention]) |
| Hidden size | 2048 |
| Attention | 8 query heads, 2 KV heads, head dim 256, sigmoid output gate |
| RoPE | partial (0.25) on full layers, full on sliding layers |
| Sliding window | 512 tokens |
| Vocabulary | 65,536 |
| Context | 32,768 tokens |
| Activation | GELU |
| Norm | RMSNorm, eps 1e-6 |

## License

Compact Open Model License v1.0. See [LICENSE](https://github.com/varun29-git/terminus-1/blob/main/LICENSE).
