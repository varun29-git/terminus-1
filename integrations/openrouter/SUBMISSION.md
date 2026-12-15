# OpenRouter listing

OpenRouter routes requests to upstream providers. To list Terminus 1, one
provider must serve it first. The cheapest path is a serverless provider that
accepts a custom model upload.

## Step 1 — pick a provider

| Provider | Custom model upload | Notes |
|---|---|---|
| Together AI | yes | `together models upload` |
| Fireworks AI | yes | `firectl model create` |
| DeepInfra | yes | dashboard upload |
| Novita AI | yes | dashboard upload |
| Hyperbolic | yes | dashboard upload |
| Replicate | yes (Cog) | slower cold start |

All of them accept a Hugging Face repo or a safetensors upload. Terminus 1
needs `trust_remote_code` because of the custom `Spark2_5` architecture, and
**most serverless providers only support a fixed set of architectures** — they
will reject an unknown one the same way vLLM does. Confirm with the provider
that they can load a custom `trust_remote_code` architecture *before* paying
for an upload. If none can, OpenRouter listing is blocked until a provider
adds `Spark2_5` support.

## Step 2 — deploy

Example with Together AI:

```bash
together models upload \
  --model-name compactintelligence/Terminus-1 \
  --model-source compactintelligence-ai/Terminus-1 \
  --base-model spark2_5
```

The provider returns an endpoint URL.

## Step 3 — submit to OpenRouter

OpenRouter's model submission form asks for:

| Field | Value |
|---|---|
| Model ID | `compactintelligence/terminus-1` |
| Name | Terminus 1 |
| Context length | 32768 |
| Max output | 8192 |
| Modality | text → text |
| Pricing | provider cost + margin |
| Provider endpoint | the URL from step 2 |
| Description | 1.7B dense multilingual model for English and eight Indic languages. |
| License | Compact Open Model License v1.0 |

## Step 4 — verify

```bash
curl https://openrouter.ai/api/v1/chat/completions \
  -H "Authorization: Bearer $OPENROUTER_API_KEY" \
  -H "Content-Type: application/json" \
  -d '{"model":"compactintelligence/terminus-1","messages":[{"role":"user","content":"Who are you?"}]}'
```

## Note

OpenRouter is a routing layer, not a host. The model must be live on a
provider before the listing is useful. If no provider supports the custom
architecture, the alternative is to host it yourself on a GPU and register
that endpoint.
