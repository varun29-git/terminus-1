# Terminus 1 launch checklist

Single source of truth for the release. Weights and demos go to Hugging Face;
code and docs go to GitHub.

## Repositories

| Purpose | Location | Status |
|---|---|---|
| Release repo (card, quickstarts, demos) | `github.com/varun29-git/terminus-1` | ✅ live (private) |
| Model weights + GGUF | `huggingface.co/compactintelligence-ai/terminus-1` | ⛔ blocked on org access |
| Space demo | `huggingface.co/spaces/compactintelligence-ai/terminus-1` | ⛔ blocked on org access |

## Assets

| Asset | Path | Size | Status |
|---|---|---|---|
| BF16 checkpoint | `/data/identity_rescue_20261212/model_final` | 3.2 GB | ✅ |
| Q4_0 GGUF | `gguf/q4_0/model.gguf` | 1.22 GB | ✅ |
| Q4_K_M GGUF | `gguf/q4_k_m/model.gguf` | 1.30 GB | ✅ |
| Q8_0 GGUF | `gguf/q8_0/model.gguf` | 1.94 GB | ✅ |
| BF16 GGUF | `gguf/bf16/model.gguf` | 3.42 GB | ✅ |
| Model card | `release/model_card_terminus1.md` | — | ✅ |
| License | Apache 2.0 | — | ✅ |
| HF Space | `release/local/hf_space/` | — | ✅ |
| Colab notebook | `release/local/colab_quickstart.ipynb` | — | ✅ |
| Ollama Modelfile | `release/local/Ollama.Modelfile` | — | ✅ |
| LM Studio metadata | `release/local/model.yaml` | — | ✅ |
| Unsloth quickstart | `release/local/unsloth_quickstart.py` | — | ✅ |

## Day 0 sequence

1. **Unblock HF org** — add `Salvor-Hardin` to `compactintelligence-ai`, or
   provide a `thinkcompact` token.
2. **Upload weights** — `python release/hf_upload.py --repo compactintelligence-ai/terminus-1`
3. **Publish Space** — push `release/local/hf_space/` to the Space repo.
4. **Ollama library PR** — `release/local/ollama_library.md`.
5. **Announce** — X thread, r/LocalLLaMA, HN Show HN.

## Day 1–2

6. LM Studio catalog submission (`release/local/lmstudio.md`).
7. indicllms.com submission (MILU, Indic-MMLU-Pro).
8. Open LLM Leaderboard + LMSYS Arena.

## Week 1

9. Spark-X2.5 co-announcement.
10. Blog post on the tokenizer / Indic story.
11. Unsloth `Spark2_5` kernel PR (optional, high value).

## Blockers

| Blocker | Owner | Fix |
|---|---|---|
| HF org write access | human | add user to org or issue org token |
| GitHub org `compactintelligence-ai` | human | create org, transfer repo |
| Announcement copy | agent | draft on request |
