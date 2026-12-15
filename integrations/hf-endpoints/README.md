# Hugging Face Inference Endpoints

**Status: the managed TGI/vLLM containers will not load this model.**

HF Inference Endpoints run TGI or vLLM under the hood. Both require the
architecture to be in their own registry, and neither has `Spark2_5ForCausalLM`
(see `../serving/README.md`). Setting `trust_remote_code` does not change that —
it only covers config and tokenizer loading.

So the "one-click hosted path" does not exist for Terminus 1 today.

## What does work

### Option A — custom container (works today)

Deploy a **custom container** that runs `llama-server` over the GGUF. This is
the only managed-endpoint path that works without new code.

1. Open https://endpoints.huggingface.co/new.
2. Choose **Custom container** (not the TGI/vLLM task containers).
3. Image: any image with `llama.cpp` built, or build one:

   ```dockerfile
   FROM ghcr.io/ggerganov/llama.cpp:server
   RUN apt-get update && apt-get install -y curl && rm -rf /var/lib/apt/lists/*
   RUN curl -L -o /models/Terminus-1-Q4_K_M.gguf \
     https://huggingface.co/compactintelligence-ai/Terminus-1-GGUF/resolve/main/Terminus-1-Q4_K_M.gguf
   ENV LLAMA_ARG_MODEL=/models/Terminus-1-Q4_K_M.gguf
   ENV LLAMA_ARG_CTX_SIZE=32768
   ENV LLAMA_ARG_HOST=0.0.0.0
   ENV LLAMA_ARG_PORT=80
   ```

4. Hardware: **CPU** is enough for a 1.7B Q4_K_M; an **L4** (24 GB) if you want
   throughput. Do not use H100.
5. Health check path: `/health`.

The container exposes `/v1/chat/completions`, so the call below works.

### Option B — self-host

`llama-server` on any small VM, or Ollama. Cheaper than a managed endpoint for
a 1.7B model, and it is what the published Ollama tag already gives you.

## Call it

```bash
curl https://<endpoint>.endpoints.huggingface.cloud/v1/chat/completions \
  -H "Authorization: Bearer $HF_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "model": "terminus-1",
    "messages": [{"role": "user", "content": "Who are you?"}],
    "max_tokens": 256
  }'
```

## Do not

- Do not select the **Text Generation Inference** or **vLLM** task containers.
  They will fail at model load with
  `Model architectures ['Spark2_5ForCausalLM'] are not supported for now.`
- Do not claim managed-endpoint support in the model card until Option A has
  actually been deployed and called once.
