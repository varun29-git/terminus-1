# Terminus 1 integrations

Configs and submission docs for the platforms Terminus 1 supports. The model
uses the custom `Spark2_5ForCausalLM` architecture, so anything outside the
llama.cpp family needs `trust_remote_code` or a conversion.

## Local inference

| Platform | Path | Status |
|---|---|---|
| llama.cpp | `quickstarts/README.md` | ✅ tested |
| llama-cpp-python | `quickstarts/README.md` | ✅ tested |
| Ollama | `quickstarts/Ollama.Modelfile` | ✅ Modelfile |
| LM Studio | `quickstarts/lmstudio.md` | ✅ quickstart |
| Jan / KoboldCpp / llamafile / GPT4All / Open WebUI | `quickstarts/README.md` | ✅ quickstarts |
| MLX (Apple Silicon) | `integrations/mlx/` | ✅ ported + uploaded |
| Docker Model Runner | `integrations/docker-model-runner/` | ✅ doc |

## Training / fine-tuning

| Platform | Path | Status |
|---|---|---|
| Unsloth | `quickstarts/unsloth_quickstart.py` | ✅ verified |
| Axolotl | `integrations/axolotl/` | ✅ config |
| LLaMA-Factory | `integrations/llama-factory/` | ✅ config |
| TRL / PEFT / DeepSpeed | via transformers | ✅ works |

## Agents / IDE

| Platform | Path | Status |
|---|---|---|
| OpenCode | `integrations/opencode/` | ✅ config |
| Continue.dev | `integrations/continue/` | ✅ config |
| Cline / Roo Code / Aider | `integrations/cline/` | ✅ doc |

## Serving

| Platform | Path | Status |
|---|---|---|
| vLLM | `integrations/serving/` | ✅ command |
| SGLang | `integrations/serving/` | ✅ command |
| TGI | `integrations/serving/` | ✅ command |
| HF Inference Endpoints | `integrations/hf-endpoints/` | ✅ doc |

## Distribution

| Platform | Path | Status |
|---|---|---|
| Hugging Face | `huggingface.co/compactintelligence-ai/Terminus-1` | ✅ live |
| HF GGUF | `huggingface.co/compactintelligence-ai/Terminus-1-GGUF` | ✅ live |
| HF MLX | `huggingface.co/compactintelligence-ai/Terminus-1-MLX` | ✅ live |
| Ollama library | `quickstarts/ollama_library.md` | ✅ doc |
| LM Studio catalog | `integrations/lmstudio/` | ✅ doc |
| OpenRouter | `integrations/openrouter/` | ✅ doc |
| Leaderboards | `integrations/leaderboards/` | ✅ doc |

## Blocked

| Platform | Blocker |
|---|---|
| HF Space demo | Gradio Spaces need a paid plan (PRO/Team) |
| GitHub org | token lacks `admin:org`; repo is under `varun29-git` |

## Troubleshooting

See [`TROUBLESHOOTING.md`](TROUBLESHOOTING.md) for the issues found on a
fresh Linux VM and their fixes. The most important:

- **`transformers==5.19.0`** is required. 4.x cannot load the tokenizer;
  5.27.x generates garbage.
- **Python ≥ 3.10** is required.
- **LLaMA-Factory** needs `pip uninstall -y kernels`.
- **Axolotl and LLaMA-Factory** need separate venvs.

See [`VM_TEST_RESULTS.md`](VM_TEST_RESULTS.md) for the full test matrix.
