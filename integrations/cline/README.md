# Cline / Roo Code / Aider with Terminus 1

All three are OpenAI-compatible clients. Point them at a local Terminus 1
server and they work without code changes.

## Start a server

```bash
# vLLM (recommended for tool use)
vllm serve compactintelligence-ai/Terminus-1 \
  --trust-remote-code --dtype bfloat16 --port 8000 \
  --max-model-len 32768

# or llama.cpp
llama-server -m Terminus-1-Q4_K_M.gguf --port 8000 -c 32768
```

## Cline (VS Code)

1. Open Cline settings → **API Provider** → **OpenAI Compatible**.
2. Base URL: `http://localhost:8000/v1`
3. API Key: any non-empty string (e.g. `dummy`).
4. Model ID: `terminus-1`
5. Context window: `32768`
6. Enable **Supports Images**: off.

## Roo Code (VS Code)

Same as Cline: **OpenAI Compatible** provider, base URL
`http://localhost:8000/v1`, model `terminus-1`.

## Aider

```bash
aider --openai-api-base http://localhost:8000/v1 \
      --openai-api-key dummy \
      --model openai/terminus-1
```

## Notes

- Tool calling depends on the server's chat template. vLLM applies the
  model's `chat_template.jinja`; verify tool calls before relying on them.
- Terminus 1 was not trained for agentic tool use in this release. Treat
  tool-calling results as experimental.
