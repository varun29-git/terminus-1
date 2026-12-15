# Ollama library submission

**Published:** https://ollama.com/varundaiyame/terminus-1

The model is on ollama.com and installable with:

```bash
ollama run varundaiyame/terminus-1
```

## How it was published

Ollama's public library is curated, but any signed-in user can push a model
to their own namespace. The push is the submission.

1. Sign in (one-time):

   ```bash
   ollama signin
   # open the printed URL and approve
   ```

2. Create the model from the GGUF:

   ```bash
   cat > Modelfile <<'EOF'
   FROM /path/to/Terminus-1-Q4_K_M.gguf
   PARAMETER temperature 0.6
   PARAMETER top_p 0.95
   PARAMETER num_ctx 32768
   PARAMETER stop "<｜end▁of▁sentence｜>"
   EOF
   ollama create terminus-1 -f Modelfile
   ```

3. Copy to your namespace and push:

   ```bash
   ollama cp terminus-1 varundaiyame/terminus-1
   ollama push varundaiyame/terminus-1
   ```

4. Verify:

   ```bash
   ollama show varundaiyame/terminus-1
   # architecture spark2_5, 1.7B, Q4_K_M, thinking + tools
   ```

## Getting into the official `library/` namespace

The `ollama run terminus-1` (no namespace) form requires Ollama staff to add
the model to the curated library. The request is filed:

- **Issue:** https://github.com/ollama/ollama/issues/20528
- Model card: https://huggingface.co/compactintelligence-ai/Terminus-1
- Published model: https://ollama.com/varundaiyame/terminus-1
- License: Compact Open Model License v1.0

Until then, `ollama run varundaiyame/terminus-1` works today.

## Verification

```bash
ollama run varundaiyame/terminus-1 "Who are you?"
# I'm Terminus 1, an AI assistant developed by Compact Intelligence.
```
