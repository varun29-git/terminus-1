# Ollama library submission

Ollama's public library is a directory in the `ollama/ollama` repository:
`library/<model>/`. A submission is a pull request that adds the model
directory.

## 1. Prepare the directory

```
library/terminus-1/
├── Modelfile
└── README.md
```

`Modelfile`:

```dockerfile
FROM ./Terminus-1-Q4_K_M.gguf

PARAMETER temperature 0.6
PARAMETER top_p 0.95
PARAMETER num_ctx 8192
PARAMETER stop "<|end▁of▁sentence|>"
```

`README.md`:

```markdown
# Terminus 1

1.7B dense multilingual model for English and eight Indic languages,
developed by Compact Intelligence.

- 65,536-token vocabulary
- hybrid sliding/full attention
- identity-tuned release

## Usage

```bash
ollama run terminus-1 "Who are you?"
```

## Links

- Hugging Face: https://huggingface.co/compactintelligence-ai/terminus-1
- License: Apache 2.0
```

## 2. Host the GGUF

Ollama's library pulls the weights from a URL in the `Modelfile` or from a
Hugging Face repo. The simplest path is to upload the GGUF files to the
Hugging Face repo and reference them:

```dockerfile
FROM https://huggingface.co/compactintelligence-ai/terminus-1/resolve/main/Terminus-1-Q4_K_M.gguf
```

## 3. Submit the PR

1. Fork `ollama/ollama`.
2. Add `library/terminus-1/Modelfile` and `library/terminus-1/README.md`.
3. Open a PR titled `Add Terminus 1 to the library`.
4. Ollama staff review the model, license, and weights.

## 4. Until it is listed

Users can install it locally:

```bash
ollama create terminus-1 -f Modelfile
ollama run terminus-1 "Who are you?"
```

## Verification

```bash
ollama run terminus-1 "Who are you?"
# I'm Terminus 1, an AI assistant developed by Compact Intelligence.
```
