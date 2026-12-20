# AWQ quantization — not applicable to this release

**Status: blocked by the serving engines, not by the quantizer.**

AWQ exists to feed vLLM and TGI. Neither engine can load
`Spark2_5ForCausalLM`:

```
vLLM registry (main, checked 15 Dec 2026):  no Spark2_5 entry
TGI model map (main, checked 15 Dec 2026):  no Spark2_5 entry
```

A 4-bit AWQ checkpoint of Terminus 1 would therefore be a file nobody can
serve. Producing it would cost GPU hours and add a repo that cannot be loaded,
so this release does not ship one.

## What already covers quantized deployment

| Path | Artifact | Status |
|---|---|---|
| llama.cpp / Ollama | `Terminus-1-GGUF` — Q4_0, Q4_K_M, Q8_0 | shipped, verified |
| Ollama | [Company GGUF route](../../quickstarts/ollama_library.md) | HF source available; company registry publication pending |
| LM Studio | `lmstudio.ai/hobermallow/terminus-1` | published |
| Apple Silicon | `Terminus-1-MLX` | shipped, verified |
| ONNX Runtime | `Terminus-1-ONNX` (fp32) | shipped, verified |

GGUF is the format the local-inference ecosystem actually consumes, and it is
already published at three quantisation levels.

## If you need vLLM

That requires an out-of-tree vLLM model plugin for `Spark2_5ForCausalLM` —
registering the architecture, implementing the attention and MLP layers against
vLLM's `Attention` and `LinearBase` interfaces, and handling the sigmoid output
gate and the mixed partial/full RoPE. That is a separate project, not a
quantization step. Once the plugin exists, AWQ becomes meaningful and
`quantize_awq.py` in this directory is the starting point.

## The script

`quantize_awq.py` is kept for that future case. It registers the architecture
with `trust_remote_code=True` and runs AutoAWQ. It needs a CUDA GPU (L4/A10G or
larger); AWQ does not run on CPU.

```bash
pip install autoawq "transformers==5.19.0"
python quantize_awq.py --output ./terminus-1-awq
```

Do not publish the result until a serving engine can load it, and do not claim
BF16 parity for any quantized checkpoint — validate it on the benchmark suites
first.
