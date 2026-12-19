---
library_name: transformers
pipeline_tag: text-generation
license: other
license_name: compact-open-model-license-v1.0
license_link: LICENSE
base_model: XHToken/Spark-X2.5-1.7B
language: [en, hi, bn, ta, te, mr, gu, kn]
tags: [terminus, multilingual, reasoning, custom_code]
---

![Terminus 1](https://huggingface.co/compactintelligence-ai/Terminus-1/resolve/main/assets/terminus-cover.png)

# Terminus 1

**More capability from a compact model.**

[Website](https://compactintelligence.in) · [Research release](https://compactintelligence.in/blog/terminus-1) · [GGUF](https://huggingface.co/compactintelligence-ai/Terminus-1-GGUF) · [MLX](https://huggingface.co/compactintelligence-ai/Terminus-1-MLX) · [License](LICENSE)

## Model overview

Terminus 1 is an open-weight multilingual language model developed by Compact Intelligence for efficient intelligence across English and seven Indian languages. It combines vocabulary reconstruction, multilingual continual pretraining and on-policy distillation with selectable reasoning effort.

- **Compact architecture:** approximately 1.57B trainable parameters in the research configuration.
- **Multilingual capability:** the research model leads every compared model up to 2.5B parameters on five Indian-language benchmarks in both thinking and non-thinking modes.
- **Reasoning:** with thinking enabled, the research model surpasses the compared Krutrim-2 12B and Param2 17B models on all five Indic benchmarks.
- **Token efficiency:** on Belebele, the rebuilt tokenizer uses fewer tokens than the Spark base tokenizer: Telugu −41.9%, Tamil −34.2%, Kannada −32.2%, Marathi −28.7%, Bengali −28.6%, Gujarati −27.0%, Hindi −24.7%. English token count changes by +0.9%.

### Model information

| Property | Description |
| :--- | :--- |
| Architecture | Dense decoder-only transformer |
| Base model | [Spark-X2.5-1.7B](https://huggingface.co/XHToken/Spark-X2.5-1.7B) |
| Research trainable parameters | Approximately 1.57B |
| Stored checkpoint parameters | Approximately 1.71B |
| Vocabulary | 65,536 |
| Languages | English, Hindi, Bengali, Tamil, Telugu, Marathi, Gujarati, Kannada |
| Weight format | BF16 Safetensors |
| Inputs / outputs | Text / text |
| Reasoning modes | Direct, low effort, high effort |

## Usage

### Transformers

The repository includes custom model code. Review it before enabling remote-code execution.

**Requirements:** Python ≥ 3.10 and `transformers==5.19.0`. Transformers 4.x cannot load the `TokenizersBackend` tokenizer; 5.27.x loads the model but generates garbage. 5.19.0 is the verified version.

```bash
pip install "transformers==5.19.0" torch accelerate safetensors
```

```python
from transformers import AutoTokenizer, AutoModelForCausalLM
repo = "compactintelligence-ai/Terminus-1"
tok = AutoTokenizer.from_pretrained(repo, trust_remote_code=True)
model = AutoModelForCausalLM.from_pretrained(repo, trust_remote_code=True,
    dtype="bfloat16", device_map="auto")
inputs = tok.apply_chat_template(
    [{"role": "user", "content": "Who are you?"}],
    tokenize=True, add_generation_prompt=True, enable_thinking=False,
    return_tensors="pt", return_dict=True).to(model.device)
output = model.generate(**inputs, max_new_tokens=256, do_sample=False)
print(tok.decode(output[0][inputs["input_ids"].shape[1]:], skip_special_tokens=True))
```

### Reasoning modes

| Mode | `enable_thinking` | `reasoning_effort` |
| :--- | :--- | :--- |
| Non-thinking | False | — |
| Thinking (low) | True | "low" |
| Thinking (high) | True | "high" |

Pass these options to `apply_chat_template`. Allow a suitable generation budget for reasoning tasks. Preserve the supplied model configuration.

For quantised local inference, see [Terminus 1 GGUF](https://huggingface.co/compactintelligence-ai/Terminus-1-GGUF). For Apple Silicon, see [Terminus 1 MLX](https://huggingface.co/compactintelligence-ai/Terminus-1-MLX).

## Training

Terminus 1 adapts the Spark backbone through vocabulary reconstruction and embedding alignment, multilingual continual pretraining, supervised fine-tuning and on-policy distillation from Spark-X2.6-4B. The reconstructed vocabulary retains 44,224 original pieces and introduces 21,312 new pieces.

Training ran on AMD Instinct MI300X accelerators using mixed FP8, BF16 and FP32 precision. See the research release for training methodology.

## Evaluation

### Comparison with open-weight models

| Model | MILU | Indic-MMLU-Pro | Indic-ARC | Belebele | English MMLU | Indic-GSM8K |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| **Terminus 1 (thinking)** | **55.3** | **45.6** | **84.0** | **74.2** | **65.5** | **76.0** |
| Terminus 1 (non-thinking) | 45.9 | 34.7 | 68.0 | 65.9 | 63.1 | 67.7 |
| Dhir-2B | 42.3 | 25.1 | 48.4 | 55.8 | 47.6 | 56.7 |
| Qwen3.5-2B | 39.7 | 26.2 | 53.6 | 52.8 | 64.1 | 34.7 |
| IndicGemma-2B † | 24.7 | 11.0 | 24.5 | 23.0 | — | 4.9 |
| Sarvam-1 2.5B † | 37.1 | 16.0 | 51.0 | 45.4 | — | 8.2 |
| Dhir-5B | 43.5 | 29.2 | 57.1 | 63.0 | 47.2 | 68.6 |
| Krutrim-2 12B | 54.5 | 29.0 | 68.9 | 67.1 | 36.0 | 62.4 |
| Param2 17B | 49.4 | 22.6 | 65.2 | 58.1 | 39.2 | 69.7 |

Research-release scores (%), higher is better. † denotes models marked in the supplied comparison graphic; its legend was not supplied. A dash denotes an unreported score. Thinking uses high effort. Comparisons are not matched for inference compute. These research measurements are distinct from the checkpoint evaluation below.

### BF16 checkpoint evaluation

These are full-dataset greedy measurements on the BF16 model, not quantized
model benchmark claims. Indic aggregates cover Hindi, Bengali, Tamil, Telugu,
Marathi, Gujarati and Kannada. Counts include the language variants; translated
versions of the same underlying questions are not independent tasks.

| Benchmark | Questions | Thinking off (%) | Thinking high (%) |
|---|---:|---:|---:|
| GSM8K | 1319 | 72.78 | 83.02 |
| Indic GSM8K | 9233 | 63.98 | 71.17 |
| MMLU | 14042 | 62.31 | 65.82 |
| IFEval (strict) | 541 | 68.39 | 73.75 |
| Indic HumanEval | 1148 | 45.47 | 60.54 |
| Indic ARC Challenge | 8204 | 68.54 | 84.15 |

Generation limits: 1,024 output tokens with thinking off; 16,384 for GSM8K and
Indic GSM8K with thinking high; 8,192 for the other thinking-high suites.
An earlier repeated
GSM8K evaluation measured 82.79%/73.24%; the later full-suite evaluation above
measured 83.02%/72.78%. Greedy GPU batch execution did not produce identical
answers across the two runs.

Raw task scores can include an answer from an unfinished generation. With
thinking high, 15.9% of IFEval and 24.56% of Indic HumanEval generations reached
the output limit. Their task scores when a natural finish is also required are
69.87% and 58.89%, respectively. Long thinking is improved but not eliminated.

### Tokenizer efficiency

On 100 parallel Belebele passages per language, token counts with the Terminus 1 tokenizer change vs the Spark base tokenizer as follows: Telugu −41.9%, Tamil −34.2%, Kannada −32.2%, Marathi −28.7%, Bengali −28.6%, Gujarati −27.0%, Hindi −24.7%, English +0.9%. These are tokenizer measurements, not measured latency or energy gains.

## Intended use and limitations

Terminus 1 is designed for multilingual assistants, translation, reasoning, code generation and resource-conscious deployments. Generated content should be verified for accuracy. Long-context quality and quantised capability require separate evaluation. Use appropriate output budgets and validate structured responses.

## License

[Compact Open Model License v1.0](LICENSE). Commercial use is free below USD 1 million in consolidated annual revenue, subject to the license terms. Research and evaluation are permitted regardless of revenue. Independently granted upstream rights are preserved.

Commercial enquiries: [build@compactintelligence.in](mailto:build@compactintelligence.in).

## Acknowledgements

Terminus 1 builds on the Spark model family from XHToken / iFLYTEK.

## Citation

```bibtex
@misc{compactintelligence2026terminus1,
  author = {{Compact Intelligence}},
  title = {Terminus 1: More Capability from a Compact Model},
  year = {2026},
  url = {https://compactintelligence.in/blog/terminus-1}
}
```
