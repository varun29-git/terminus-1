# Terminus 1 launch checklist

Single source of truth for the release. Weights and demos go to Hugging Face;
code and docs go to GitHub.

## Repositories

| Purpose | Location | Status |
|---|---|---|
| Release repo (card, quickstarts, demos) | `github.com/varun29-git/terminus-1` | ✅ live (private) |
| Model weights (BF16) | `huggingface.co/compactintelligence-ai/Terminus-1` | ✅ live (public) |
| GGUF variants | `huggingface.co/compactintelligence-ai/Terminus-1-GGUF` | ✅ live (public) |
| Space demo | `huggingface.co/spaces/compactintelligence-ai/terminus-1` | ⛔ needs Team plan |
| Org profile | `huggingface.co/compactintelligence-ai` | ✅ live (static) |

## Assets

| Asset | Path | Size | Status |
|---|---|---|---|
| BF16 checkpoint (`model_final`) | `/data/identity_rescue_20261212/model_final` | 3.42 GB | ✅ uploaded |
| Q4_0 GGUF | `gguf/q4_0/model.gguf` | 1.22 GB | ✅ uploaded |
| Q4_K_M GGUF | `gguf/q4_k_m/model.gguf` | 1.30 GB | ✅ uploaded |
| Q8_0 GGUF | `gguf/q8_0/model.gguf` | 1.94 GB | ✅ uploaded |
| BF16 GGUF | `gguf/bf16/model.gguf` | 3.42 GB | ⛔ optional |
| Model card | `release/model_card_terminus1.md` | — | ✅ live on HF |
| License | Compact Open Model License v1.0 | — | ✅ live on HF |
| HF Space app | `release/local/hf_space/` | — | ✅ built, ⛔ not hosted |
| Colab notebook | `release/local/colab_quickstart.ipynb` | — | ✅ |
| Ollama Modelfile | `release/local/Ollama.Modelfile` | — | ✅ |
| LM Studio metadata | `release/local/model.yaml` | — | ✅ |
| Unsloth quickstart | `release/local/unsloth_quickstart.py` | — | ✅ |

## Verified

| Runtime | Status |
|---|---|
| llama.cpp | ✅ tested, 70 tok/s, correct identity |
| llama-cpp-python | ✅ tested, correct identity |
| Unsloth | ✅ load + inference + LoRA (0.34% trainable) |
| transformers | ✅ BF16 loads with `trust_remote_code=True` |
| vLLM / SGLang / TGI | ⛔ architecture not in their registries |
| MLX (Apple Silicon) | ✅ ported, ~22 tok/s, English + Hindi + thinking verified |
| Ollama / LM Studio / Jan / KoboldCpp / llamafile / GPT4All / Open WebUI | ✅ quickstarts ready |

## Integrations

Configs and submission docs live in `release/integrations/`.

| Integration | Path | Status |
|---|---|---|
| MLX model file | `integrations/mlx/spark2_5.py` | ✅ verified |
| MLX weights | `huggingface.co/compactintelligence-ai/Terminus-1-MLX` | ✅ live (public) |
| Axolotl LoRA | `integrations/axolotl/terminus-1-lora.yml` | ✅ |
| LLaMA-Factory LoRA | `integrations/llama-factory/terminus-1-lora.yaml` | ✅ |
| OpenCode | `integrations/opencode/opencode.json` | ✅ |
| Continue.dev | `integrations/continue/config.yaml` | ✅ |
| Cline / Roo / Aider | `integrations/cline/README.md` | ✅ |
| LM Studio catalog | `integrations/lmstudio/SUBMISSION.md` | ✅ doc |
| OpenRouter | `integrations/openrouter/SUBMISSION.md` | ✅ doc |
| Leaderboards | `integrations/leaderboards/SUBMISSION.md` | ✅ doc |
| Docker Model Runner | `integrations/docker-model-runner/README.md` | ✅ doc |
| HF Inference Endpoints | `integrations/hf-endpoints/README.md` | ⚠️ custom container only |
| vLLM / SGLang / TGI | `integrations/serving/README.md` | ⛔ blocked, arch unsupported |
| ONNX | `huggingface.co/compactintelligence-ai/Terminus-1-ONNX` | ✅ live, verified |

## Day 0 sequence

1. ✅ **HF model repo** — BF16 `model_final` live.
2. ✅ **HF GGUF repo** — Q4_0, Q4_K_M, Q8_0 live.
3. ✅ **GitHub release repo** — card, quickstarts, demos, launch checklist.
4. ⛔ **HF Space** — blocked on Team plan (Gradio Spaces are paid).
5. ⛔ **Ollama library PR** — `release/local/ollama_library.md`.
6. ⛔ **Announce** — X thread, r/LocalLLaMA, HN Show HN.

## Day 1–2

7. LM Studio catalog submission (`release/local/lmstudio.md`).
8. indicllms.com submission (MILU, Indic-MMLU-Pro).
9. Open LLM Leaderboard + LMSYS Arena.

## Week 1

10. Spark-X2.5 co-announcement.
11. Blog post on the tokenizer / Indic story.
12. Unsloth `Spark2_5` kernel PR (optional, high value).

## Blockers

| Blocker | Owner | Fix |
|---|---|---|
| HF Space hosting | human | upgrade org to Team/Enterprise, or user to PRO |
| GitHub org `compactintelligence-ai` | human | create org, transfer repo |
| Announcement copy | agent | draft on request |
