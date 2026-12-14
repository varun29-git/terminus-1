# Ollama library submission

Ollama's public library (https://ollama.com/library) is curated. Models are
not added by a simple PR to `ollama/ollama`; the library is maintained by
Ollama staff. The path is:

1. Publish the GGUF on Hugging Face (done:
   `compactintelligence-ai/Terminus-1-GGUF`).
2. Submit a request through the Ollama website / Discord / GitHub issue with
   the model card and the GGUF URL.
3. Ollama staff review the model, license, and weights, then add it to the
   library.

## What to submit

| Field | Value |
|---|---|
| Model name | `terminus-1` |
| Publisher | Compact Intelligence |
| GGUF repo | https://huggingface.co/compactintelligence-ai/Terminus-1-GGUF |
| Model card | https://huggingface.co/compactintelligence-ai/Terminus-1 |
| License | Compact Open Model License v1.0 |
| Context | 32768 |
| Languages | en, hi, bn, ta, te, mr, gu, kn |
| Quantizations | Q4_0, Q4_K_M, Q8_0 |

## Modelfile

```dockerfile
FROM https://huggingface.co/compactintelligence-ai/Terminus-1-GGUF/resolve/main/Terminus-1-Q4_K_M.gguf

PARAMETER temperature 0.6
PARAMETER top_p 0.95
PARAMETER num_ctx 32768
PARAMETER stop "<｜end▁of▁sentence｜>"
```

## Until it is listed

Users can run it locally from the GGUF:

```bash
# Direct from Hugging Face
ollama run hf.co/compactintelligence-ai/Terminus-1-GGUF:Q4_K_M

# Or build from the Modelfile
ollama create terminus-1 -f Modelfile
ollama run terminus-1 "Who are you?"
```

## Verification

```bash
ollama run terminus-1 "Who are you?"
# I'm Terminus 1, an AI assistant developed by Compact Intelligence.
```

## Note

`ollama run hf.co/<repo>` works today without a library listing, because
Ollama can pull GGUF directly from Hugging Face. The library listing is a
discovery improvement, not a functional requirement.
