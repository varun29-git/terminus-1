# Production serving: vLLM, SGLang, TGI

Terminus 1 uses the custom `Spark2_5ForCausalLM` architecture, so every
server needs `trust_remote_code` enabled.

## vLLM

```bash
vllm serve compactintelligence-ai/Terminus-1 \
  --trust-remote-code \
  --dtype bfloat16 \
  --max-model-len 32768 \
  --port 8000
```

OpenAI-compatible API at `http://localhost:8000/v1`.

```bash
curl http://localhost:8000/v1/chat/completions \
  -H 'Content-Type: application/json' \
  -d '{"model":"compactintelligence-ai/Terminus-1","messages":[{"role":"user","content":"Who are you?"}],"max_tokens":128}'
```

## SGLang

```bash
python -m sglang.launch_server \
  --model-path compactintelligence-ai/Terminus-1 \
  --trust-remote-code \
  --dtype bfloat16 \
  --context-length 32768 \
  --port 30000
```

OpenAI-compatible API at `http://localhost:30000/v1`.

## TGI

```bash
docker run --gpus all -p 8080:80 \
  -v $PWD/data:/data \
  ghcr.io/huggingface/text-generation-inference:latest \
  --model-id compactintelligence-ai/Terminus-1 \
  --trust-remote-code \
  --max-input-tokens 32768 \
  --max-total-tokens 40960
```

## Notes

- All three apply the model's `chat_template.jinja`, so `enable_thinking` and
  `reasoning_effort` work through the chat template.
- For thinking mode, raise the output budget (8k–32k) or the model will be
  cut off mid-reasoning.
- The sliding-window layers (512) and full-attention layers alternate; the
  servers handle this through the model code.
- Quantized serving (AWQ/GPTQ/FP8) needs a quantized checkpoint; the BF16
  repo is the reference.
