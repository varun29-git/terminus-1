# Production serving: vLLM, SGLang, TGI

**Status: not supported without an out-of-tree plugin.**

Terminus 1 uses the custom `Spark2_5ForCausalLM` architecture. `trust_remote_code`
does **not** make these servers work: it lets them load a custom config and
tokenizer, but the model architecture itself must be registered in the server's
own model registry.

Checked against upstream `main` on 15 Dec 2026:

| Server | `Spark2_5` in registry | Result |
|---|---|---|
| vLLM | no | `Model architectures ['Spark2_5ForCausalLM'] are not supported for now.` |
| SGLang | no | same class of failure |
| TGI | no | same class of failure |

The commands below are therefore **not runnable today**. They are kept as the
target shape for a future plugin, not as instructions.

## What works today

| Path | Command | Verified |
|---|---|---|
| Ollama | `ollama run varundaiyame/terminus-1` | yes |
| llama.cpp | `llama-cli -m Terminus-1-Q4_K_M.gguf` | yes, 70 tok/s on Apple Silicon |
| MLX | `mlx_lm.generate --model compactintelligence-ai/Terminus-1-MLX` | yes, ~22 tok/s |
| transformers | `AutoModelForCausalLM.from_pretrained(..., trust_remote_code=True)` | yes |
| ONNX Runtime | `Terminus-1-ONNX` | yes, forward pass only |

For an OpenAI-compatible HTTP API today, put **llama.cpp's server** in front of
the GGUF:

```bash
llama-server -m Terminus-1-Q4_K_M.gguf --host 0.0.0.0 --port 8000 -c 32768
```

That exposes `/v1/chat/completions` and is the only OpenAI-compatible path that
works without new code.

## What a vLLM plugin would take

1. Register `Spark2_5ForCausalLM` in vLLM's model registry.
2. Implement the decoder layer against vLLM's `Attention` and `LinearBase`
   interfaces, including:
   - the fused QKV projection with 8 query heads and 2 KV heads,
   - the **sigmoid output gate** (`g_proj`, per-head, applied after attention),
   - **mixed RoPE** — partial (0.25) on full-attention layers, full on
     sliding-window layers, with different `rope_theta` (5e6 vs 1e4),
   - the 512-token sliding window on 21 of 28 layers.
3. Wire up paged attention and the KV cache.

That is a project, not a config change. Until it exists, do not advertise vLLM,
SGLang or TGI support for this model.

## Reference commands (not runnable yet)

```bash
# vLLM — will fail with "not supported for now"
vllm serve compactintelligence-ai/Terminus-1 --trust-remote-code --dtype bfloat16

# SGLang — same
python -m sglang.launch_server --model-path compactintelligence-ai/Terminus-1 --trust-remote-code

# TGI — same
docker run --gpus all -p 8080:80 ghcr.io/huggingface/text-generation-inference:latest \
  --model-id compactintelligence-ai/Terminus-1 --trust-remote-code
```

## Notes that still apply

- The model's `chat_template.jinja` carries `enable_thinking` and
  `reasoning_effort`; any server that applies the template gets both modes.
- For thinking mode, raise the output budget (8k–32k) or the model is cut off
  mid-reasoning.
- Quantized serving (AWQ/GPTQ/FP8) needs a quantized checkpoint **and** a
  server that can load the architecture. Neither exists yet; see
  `../awq/README.md`.
