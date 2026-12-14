# LM Studio integration

LM Studio runs GGUF models through llama.cpp, so Terminus 1 works with the
existing GGUF files. No conversion is needed.

## 1. Install the model locally

LM Studio scans `~/.lmstudio/models/<publisher>/<model>/`.

```bash
mkdir -p ~/.lmstudio/models/compactintelligence/terminus-1
cp Terminus-1-Q4_K_M.gguf ~/.lmstudio/models/compactintelligence/terminus-1/
```

Then in LM Studio: **My Models → Refresh**. The model appears as
`compactintelligence/terminus-1`.

## 2. Recommended settings

| Setting | Value |
|---|---|
| Context length | 8192 (up to 32768 if RAM allows) |
| GPU offload | max layers that fit |
| Temperature | 0.6 |
| Top-p | 0.95 |
| Chat template | embedded in the GGUF |

LM Studio reads the embedded `<|System|>…<|User|>…<|Bot|>` template, so no
manual prompt formatting is needed.

## 3. Optional model metadata

LM Studio reads a `model.yaml` next to the GGUF for display metadata:

```yaml
name: Terminus 1
publisher: Compact Intelligence
architecture: spark2_5
quantization: Q4_K_M
context_length: 8192
description: >
  1.7B dense multilingual model for English and eight Indic languages.
  Identity-tuned release.
```

## 4. Publish to the LM Studio catalog

LM Studio's catalog is curated. To submit:

1. Host the GGUF on Hugging Face (the `compactintelligence-ai/terminus-1`
   repo already carries the BF16 weights; add the GGUF files there).
2. Open the LM Studio community catalog form and submit the repo URL,
   quantization, and a short description.
3. LM Studio staff review and list it.

Until it is listed, users can install it with the manual copy in step 1.

## 5. Verify

```bash
# after loading in LM Studio, the local server exposes an OpenAI API
curl http://localhost:1234/v1/chat/completions \
  -H 'Content-Type: application/json' \
  -d '{"messages":[{"role":"user","content":"Who are you?"}],"max_tokens":64}'
```

Expected: `I'm Terminus 1, an AI assistant developed by Compact Intelligence.`
