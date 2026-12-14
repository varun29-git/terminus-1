# Docker Model Runner

Docker Model Runner (DMR) distributes models as OCI artifacts through Docker
Hub or any OCI registry. It runs llama.cpp under the hood, so the existing
GGUF works without conversion.

## Prerequisites

- Docker Desktop 4.40+ (or Docker Engine with `docker-model-plugin`)
- The GGUF file: `Terminus-1-Q4_K_M.gguf`

## Package the model

```bash
# Pull the GGUF from Hugging Face
huggingface-cli download compactintelligence-ai/Terminus-1-GGUF \
  Terminus-1-Q4_K_M.gguf --local-dir .

# Package as an OCI artifact
docker model package \
  --gguf Terminus-1-Q4_K_M.gguf \
  --context-size 32768 \
  --temperature 0.6 \
  --top-p 0.95 \
  compactintelligence/terminus-1:Q4_K_M
```

## Push to Docker Hub

```bash
docker login
docker model push compactintelligence/terminus-1:Q4_K_M
```

## Run

```bash
docker model run compactintelligence/terminus-1:Q4_K_M "Who are you?"
```

DMR exposes an OpenAI-compatible API on port 12434 by default:

```bash
curl http://localhost:12434/engines/v1/chat/completions \
  -H 'Content-Type: application/json' \
  -d '{"model":"compactintelligence/terminus-1:Q4_K_M","messages":[{"role":"user","content":"Who are you?"}]}'
```

## Docker Compose

```yaml
services:
  terminus:
    image: docker/model-runner:latest
    command: ["compactintelligence/terminus-1:Q4_K_M"]
    ports:
      - "12434:12434"
    volumes:
      - model-cache:/root/.cache
volumes:
  model-cache:
```

## Notes

- DMR uses llama.cpp, so the GGUF chat template is embedded and applied
  automatically.
- The context size is set at package time; 32768 matches the trained window.
- For GPU acceleration, DMR picks up CUDA/ROCm/Metal automatically.
