# Hugging Face Inference Endpoints

Deploy Terminus 1 as a managed endpoint on Hugging Face. This is the
one-click hosted path for developers who do not want to run a GPU.

## Prerequisites

- A Hugging Face account with billing enabled.
- The model repo: `compactintelligence-ai/Terminus-1`.

## Create the endpoint

1. Open https://endpoints.huggingface.co/new.
2. Model repository: `compactintelligence-ai/Terminus-1`.
3. Task: **Text Generation**.
4. Hardware: **NVIDIA L4** (24 GB) or **A10G** (24 GB). Do not use H100.
5. Container: **Text Generation Inference (TGI)** or **vLLM**.
6. Set `trust_remote_code` to **true** (the custom `Spark2_5` architecture).
7. Max input length: 32768. Max output length: 8192.
8. Create the endpoint.

## Call it

```bash
curl https://<endpoint>.endpoints.huggingface.cloud/v1/chat/completions \
  -H "Authorization: Bearer $HF_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "model": "tgi",
    "messages": [{"role": "user", "content": "Who are you?"}],
    "max_tokens": 128
  }'
```

## Notes

- The custom architecture needs `trust_remote_code`. Confirm the container
  supports it before creating the endpoint.
- L4/A10G fit the 1.7B BF16 model with room for a 32k context.
- For higher throughput, use vLLM with `--dtype bfloat16`.
- Endpoints bill by the hour; scale to zero when idle if the plan allows.

## Alternative: Inference Providers

If a managed endpoint is too expensive, route through a serverless provider
(Together, Fireworks, Novita, Hyperbolic) that accepts a custom model upload.
See `integrations/openrouter/SUBMISSION.md` for the provider list.
