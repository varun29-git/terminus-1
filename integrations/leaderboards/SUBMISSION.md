# Leaderboard submissions

Terminus 1 has full-set scores for the suites below. Submit the model and the
scores; each leaderboard has its own prompt format and parser, so the numbers
may differ from the internal measurements.

## Open LLM Leaderboard (Hugging Face)

- URL: https://huggingface.co/spaces/open-llm-leaderboard/open_llm_leaderboard
- Submit the model repo: `compactintelligence-ai/Terminus-1`
- The leaderboard runs its own harness. It needs `trust_remote_code` support;
  check that the Space accepts custom architectures before submitting.
- Suites: IFEval, BBH, MATH, GPQA, MUSR, MMLU-Pro.

## LMSYS Chatbot Arena

- URL: https://chat.lmsys.org
- Submit via the "Add model" form.
- Needs an OpenAI-compatible endpoint. Host Terminus 1 on vLLM and provide the
  URL, or ask LMSYS to host it.
- Arena is human preference, not benchmark accuracy.

## Artificial Analysis

- URL: https://artificialanalysis.ai
- Submit the model and an endpoint. They run their own speed and quality
  suite.

## IndicLLMS

- URL: https://indicllms.com
- Email submission with MILU and Indic-MMLU-Pro scores.
- This is the most relevant leaderboard for the Indic story.

## MILU

- URL: https://github.com/AI4Bharat/MILU
- Submit the model card and the MILU score. The harness is public.

## BhashaBench

- Submit the model card and the BhashaBench score.

## AI4Bharat

- Collaboration channel: https://ai4bharat.iitm.ac.in
- Share the model card and the Indic benchmark results.

## Scores to submit

| Benchmark | Non-thinking | Thinking high |
|---|---:|---:|
| MILU | 45.9 | 55.3 |
| Indic-MMLU-Pro | 34.7 | 45.6 |
| Indic-ARC-Challenge | 68.0 | 84.0 |
| Belebele | 65.9 | 74.2 |
| English MMLU | 63.1 | 65.5 |
| Indic-GSM8K | 67.7 | 76.0 |
| GSM8K | 72.78 | 83.02 |
| IFEval (strict) | 68.39 | 73.75 |
| Indic-HumanEval | 45.47 | 60.54 |

## Caveat

These are internal measurements with the prompts and caps documented in the
model card. Leaderboards use different prompts, caps, and parsers, so the
submitted numbers may not match. Report the internal numbers as internal.
