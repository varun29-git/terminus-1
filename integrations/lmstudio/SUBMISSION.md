# LM Studio catalog submission

LM Studio's model catalog is curated. The GGUF files are already on Hugging
Face, so the submission is a metadata form, not an upload.

## Prerequisites

- GGUF repo: https://huggingface.co/compactintelligence-ai/Terminus-1-GGUF
- Model card: https://huggingface.co/compactintelligence-ai/Terminus-1
- License: Compact Open Model License v1.0

## Submission fields

| Field | Value |
|---|---|
| Model name | Terminus 1 |
| Publisher | Compact Intelligence |
| Architecture | `spark2_5` |
| Quantizations | Q4_0, Q4_K_M, Q8_0 |
| Context length | 32768 |
| Languages | en, hi, bn, ta, te, mr, gu, kn |
| License | Compact Open Model License v1.0 |
| Repo | `compactintelligence-ai/Terminus-1-GGUF` |
| Description | 1.7B dense multilingual model for English and eight Indic languages. Identity-tuned release with hybrid sliding/full attention and a 65,536-token vocabulary. |

## Steps

1. Open the LM Studio community catalog submission form
   (linked from https://lmstudio.ai/models).
2. Submit the GGUF repo URL and the fields above.
3. LM Studio staff review the license and weights.
4. Once listed, users install with one click.

## Until listed

Users can install manually:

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
