# Integration test results — AWS VM

Tested on a fresh Amazon Linux 2023 `t3.medium` (2 vCPU, 4 GB RAM, 30 GB gp3)
in `us-west-2`, account `980222010108` (Compact Intelligence). Instance
`i-028e22b5513a4d6f0`, public IP `35.93.248.144`.

## Results

| Integration | Result | Evidence |
|---|---|---|
| **llama.cpp** | ✅ works | built from source, Q4_K_M, 7.7 tok/s, correct identity |
| **Ollama** | ✅ works | `ollama create` from GGUF, correct identity |
| **llama-cpp-python** | ✅ works | 0.3.38, correct identity |
| **transformers** | ✅ works | 5.19.0 + torch 2.15.0 CPU, correct identity |
| **OpenAI-compatible API** | ✅ works | `/v1/models` and `/v1/chat/completions` via Ollama |
| **Axolotl** | ✅ works | 0.19.0, `axolotl preprocess` succeeds |
| **LLaMA-Factory** | ✅ works | 0.9.5, config validates, loads 1.71B params |
| **OpenCode / Continue / Cline** | ✅ configs valid | JSON/YAML parse; endpoint confirmed live |
| **Docker Model Runner** | ⛔ N/A on Linux | Docker Desktop-only; `docker-model-plugin` not in AL2023/CentOS repos |
| **vLLM / SGLang / TGI** | ⛔ GPU-only | CPU VM cannot serve; validated by config only |
| **MLX** | ⛔ N/A | Apple Silicon only |

## Key findings

1. **transformers must be 5.19.0.** The model's `tokenizer_config.json` uses
   `TokenizersBackend`, which only exists in transformers 5.x. With 4.57.6 the
   tokenizer fails to load; with 5.27.1 the model generates garbage (`IIII…`).
   Pin `transformers==5.19.0`.

2. **Python must be ≥3.10.** transformers 5.x requires it. Amazon Linux 2023
   ships 3.9, so install `python3.11`.

3. **`/tmp` is a 1.9 GB tmpfs.** The 1.3 GB GGUF fills it. Put models and venvs
   on `/home/ec2-user` and set `TMPDIR=/home/ec2-user/tmp`.

4. **LLaMA-Factory needs `kernels` removed.** The optional `kernels` package
   conflicts with transformers 5.6.0 (`Either a revision or a version must be
   specified`). `pip uninstall kernels` fixes it.

5. **Axolotl and LLaMA-Factory conflict.** LLaMA-Factory downgrades
   transformers/torch, breaking Axolotl. Use separate venvs.

6. **4 GB RAM is enough for CPU inference** of the Q4_K_M GGUF (llama.cpp,
   Ollama, llama-cpp-python) and for loading the BF16 model in transformers
   with `low_cpu_mem_usage=True`. It is not enough for vLLM CPU serving.

## Commands that worked

```bash
# llama.cpp
./build/bin/llama-cli -m Terminus-1-Q4_K_M.gguf -st -p "Who are you?" -n 32 -t 4 -c 2048

# Ollama
ollama create terminus-1 -f Modelfile
ollama run terminus-1 "Who are you?"

# llama-cpp-python
python -c "from llama_cpp import Llama; ..."

# transformers (Python 3.11, transformers==5.19.0)
python -c "from transformers import AutoModelForCausalLM, AutoTokenizer; ..."

# OpenAI API
curl http://localhost:11434/v1/chat/completions -d '{"model":"terminus-1",...}'
```

## Cleanup

The instance is still running. To stop it:

```bash
AWS_PROFILE=dest AWS_DEFAULT_REGION=us-west-2 \
  aws ec2 terminate-instances --instance-ids i-028e22b5513a4d6f0
```
