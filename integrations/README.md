# Terminus 1 integrations

Configs and submission docs for the platforms Terminus 1 supports. The model
uses the custom `Spark2_5ForCausalLM` architecture. That matters more than
`trust_remote_code` suggests: transformers can load it, but **vLLM, SGLang and
TGI cannot**, because they require the architecture in their own registry.
The llama.cpp family (GGUF) and MLX are the paths that work end to end.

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
| **MCP (Claude, Cursor, VS Code, Cline)** | `integrations/mcp/` | ✅ built + tested, 13 tools |

## Serving

| Platform | Path | Status |
|---|---|---|
| vLLM | `integrations/serving/` | ⛔ arch not in registry |
| SGLang | `integrations/serving/` | ⛔ arch not in registry |
| TGI | `integrations/serving/` | ⛔ arch not in registry |
| llama.cpp server | `integrations/serving/` | ✅ OpenAI-compatible, works |
| HF Inference Endpoints | `integrations/hf-endpoints/` | ⚠️ custom container only |

## Distribution

| Platform | Path | Status |
|---|---|---|
| Hugging Face | `huggingface.co/compactintelligence-ai/Terminus-1` | ✅ live |
| HF Base | `huggingface.co/compactintelligence-ai/Terminus-1-Base` | ✅ recovered CPT update 720, functional checks passed; benchmarks pending |
| HF GGUF | `huggingface.co/compactintelligence-ai/Terminus-1-GGUF` | ✅ live |
| HF MLX | `huggingface.co/compactintelligence-ai/Terminus-1-MLX` | ✅ live |
| HF ONNX | `huggingface.co/compactintelligence-ai/Terminus-1-ONNX` | ✅ live, verified |
| Ollama | `ollama run hf.co/compactintelligence-ai/Terminus-1-GGUF:Q4_K_M` | ✅ live |
| Ollama library | `quickstarts/ollama_library.md` | ⏳ issue 20528 open |
| LM Studio | `lmstudio.ai/hobermallow/terminus-1` | ✅ live |
| OpenRouter | `integrations/openrouter/` | ⚠️ needs a provider that loads the arch |
| Leaderboards | `integrations/leaderboards/` | ⚠️ 3 of 5 dead; IndicLLMs email ready |

## Blocked

| Platform | Blocker |
|---|---|
| vLLM / SGLang / TGI | architecture not in their registries; needs an out-of-tree plugin |
| AWQ / GPTQ | pointless until a server can load the arch |
| HF Space under the org | Docker Spaces need a Team plan; runs under `Salvor-Hardin` |
| GitHub org | token lacks `admin:org`; repo is under `varun29-git` |
| LMSYS / Artificial Analysis | need a hosted OpenAI-compatible endpoint |

## Troubleshooting

See [`TROUBLESHOOTING.md`](TROUBLESHOOTING.md) for the issues found on a
fresh Linux VM and their fixes. The most important:

- **`transformers==5.19.0`** is required. 4.x cannot load the tokenizer;
  5.27.x generates garbage.
- **Python ≥ 3.10** is required.
- **LLaMA-Factory** needs `pip uninstall -y kernels`.
- **Axolotl and LLaMA-Factory** need separate venvs.

See [`VM_TEST_RESULTS.md`](VM_TEST_RESULTS.md) for the full test matrix.
