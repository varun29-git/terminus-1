# LM Studio catalog submission

**Published:** https://lmstudio.ai/hobermallow/terminus-1 (Revision 1)

The model is on the LM Studio Hub and installable with:

```bash
lms get hobermallow/terminus-1
```

## How it was published

LM Studio's modern path is the Hub (`lms push`), not the archived
`lmstudio-ai/model-catalog` repo.

1. Install the LM Studio app (the `lms` CLI needs it running):

   ```bash
   brew install --cask lm-studio
   open "/Applications/LM Studio.app"
   ```

2. Sign in:

   ```bash
   lms login
   # open the printed https://lmstudio.ai/pairing?code=... URL
   ```

3. Create a `model.yaml`:

   ```yaml
   model: hobermallow/terminus-1
   base:
     - key: compactintelligence-ai/Terminus-1-GGUF
       sources:
         - type: huggingface
           user: compactintelligence-ai
           repo: Terminus-1-GGUF
   metadataOverrides:
     domain: llm
     architectures:
       - spark2_5
     compatibilityTypes:
       - gguf
     paramsStrings:
       - 1.7B
     contextLengths:
       - 32768
     vision: false
     reasoning: true
     trainedForToolUse: false
   ```

4. Push:

   ```bash
   lms push -y
   ```

## Manual install (until the Hub listing is indexed)

```bash
mkdir -p ~/.lmstudio/models/compactintelligence/terminus-1
cp Terminus-1-Q4_K_M.gguf ~/.lmstudio/models/compactintelligence/terminus-1/
```

Then **My Models → Refresh** in LM Studio.

## Verification

```bash
curl http://localhost:1234/v1/chat/completions \
  -H 'Content-Type: application/json' \
  -d '{"messages":[{"role":"user","content":"Who are you?"}],"max_tokens":64}'
```

Expected: `I'm Terminus 1, an AI assistant developed by Compact Intelligence.`
