# Leaderboard submissions — status

Checked 15 Dec 2026. Three of the five leaderboards originally listed are no
longer submittable; the two that are need a channel this repo cannot drive
directly (email, or a hosted OpenAI-compatible endpoint).

| Leaderboard | Status | Why |
|---|---|---|
| Open LLM Leaderboard (HF) | **Retired** | HF announced retirement in Space discussion #1135 ("It's been a wild ride, folks :)"). No submissions accepted. |
| BhashaBench | **Dead** | `bhashabench.com` does not resolve (HTTP 000). |
| MILU (AI4Bharat) | **Not a leaderboard** | `AI4Bharat/MILU` is an evaluation harness. No results table, no submission channel, no open issues. Run it and report the number yourself. |
| IndicLLMs | **Live — email** | `indicllms.com/submit-a-model` → email `support@codersgenai.com`. They run every model locally through **Ollama**, which Terminus 1 already publishes. Draft below. |
| LMSYS Chatbot Arena | **Live — needs endpoint** | Requires a public OpenAI-compatible endpoint. The HF Space is Gradio, not OpenAI-compatible. |
| Artificial Analysis | **Live — contact form** | `artificialanalysis.ai/contact`. They evaluate models they can run; an endpoint helps. |

## IndicLLMs — ready to send

**To:** support@codersgenai.com
**Subject:** Model submission: Terminus 1 (1.57B, English + 7 Indian languages)

```
Hello,

I would like to submit Terminus 1 for the Indic LLM Leaderboard.

Model: Terminus 1
Maker: Compact Intelligence
Parameters: 1.57B
Context: 32,768 tokens
Languages: English, Hindi, Bengali, Tamil, Telugu, Marathi, Gujarati,
Kannada
Modes: thinking and non-thinking
License: Compact Open Model License v1.0 (permits evaluation and publishing
results)

Links
- Hugging Face (BF16): https://huggingface.co/compactintelligence-ai/Terminus-1
- GGUF: https://huggingface.co/compactintelligence-ai/Terminus-1-GGUF
- Ollama: https://github.com/varun29-git/terminus-1/blob/main/quickstarts/ollama_library.md
- Recommended quantisation: Q4_K_M (GGUF), or the Ollama tag above
- Chat template: standard, shipped in tokenizer_config.json
- Website: https://github.com/varun29-git/terminus-1

Internal measurements (our prompts and caps, not yours — reported as internal):
- MILU 45.9 non-thinking / 55.3 thinking
- Indic-MMLU-Pro 34.7 / 45.6
- Indic-ARC-Challenge 68.0 / 84.0
- Belebele 65.9 / 74.2
- Indic-GSM8K 67.7 / 76.0

Please test the non-thinking mode; the thinking mode emits a reasoning block
before the answer and may need a different parser.

Thank you,
Compact Intelligence
```

## LMSYS / Artificial Analysis — what unblocks them

Both want an OpenAI-compatible endpoint. Options, cheapest first:

1. **HF Inference Endpoint** on `compactintelligence-ai/Terminus-1` — needs a
   custom handler for `Spark2_5ForCausalLM`, billed hourly while running.
2. **A small always-on VM** running vLLM — needs a GPU for vLLM, so not cheap.
3. **Skip both.** Arena is human preference and needs sustained traffic to be
   meaningful; a 1.7B model will not move the ranking.

Recommendation: send the IndicLLMs email (highest relevance, zero cost, they
already run Ollama), and treat LMSYS/AA as optional until there is a hosted
endpoint worth pointing at.
