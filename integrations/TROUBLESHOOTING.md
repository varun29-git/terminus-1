# Troubleshooting

Issues found while testing Terminus 1 on a fresh Amazon Linux 2023
`t3.medium` (2 vCPU, 4 GB RAM). Each entry has the symptom and the fix.

## transformers version

**Symptom:** `ValueError: Tokenizer class TokenizersBackend does not exist or
is not currently imported.`

**Cause:** transformers 4.x does not have the `TokenizersBackend` class that
the model's `tokenizer_config.json` uses.

**Fix:** install transformers 5.x:

```bash
pip install "transformers==5.19.0"
```

**Symptom:** the model loads but generates `IIIIIIII…` (repeated token).

**Cause:** transformers 5.27.x changed the attention-mask API; the custom
`modeling_spark.py` uses the 5.19 API.

**Fix:** pin `transformers==5.19.0`. This is the verified version.

## Python version

**Symptom:** `No matching distribution found for transformers>=5.0`.

**Cause:** transformers 5.x requires Python ≥ 3.10. Amazon Linux 2023 ships
Python 3.9.

**Fix:**

```bash
sudo dnf install -y python3.11 python3.11-pip
python3.11 -m venv venv
```

## `/tmp` is a small tmpfs

**Symptom:** `OSError: [Errno 28] No space left on device` during `pip
install` or model download.

**Cause:** on Amazon Linux 2023, `/tmp` is a 1.9 GB tmpfs. The 1.3 GB GGUF
fills it.

**Fix:** put models and venvs on the root volume and point `TMPDIR` there:

```bash
mkdir -p /home/ec2-user/tmp
export TMPDIR=/home/ec2-user/tmp
```

## LLaMA-Factory: `kernels` conflict

**Symptom:** `ValueError: Either a revision or a version must be specified.`
when running `llamafactory-cli`.

**Cause:** the optional `kernels` package is incompatible with the
transformers version LLaMA-Factory pins.

**Fix:**

```bash
pip uninstall -y kernels
```

## Axolotl and LLaMA-Factory conflict

**Symptom:** installing LLaMA-Factory breaks Axolotl (transformers/torch
downgraded).

**Cause:** the two frameworks pin different transformers/torch versions.

**Fix:** use separate virtual environments:

```bash
python3.11 -m venv venv-axolotl
python3.11 -m venv venv-llamafactory
```

## Docker Model Runner

**Symptom:** `docker: 'model' is not a docker command.`

**Cause:** Docker Model Runner is a Docker Desktop feature. The
`docker-model-plugin` package is not in the Amazon Linux 2023 or CentOS
repos.

**Fix:** run Docker Model Runner on Docker Desktop (macOS/Windows), or use
Ollama / llama.cpp on Linux. The GGUF is identical.

## vLLM / SGLang / TGI

**Symptom:** `Model architectures ['Spark2_5ForCausalLM'] are not supported for now.`

**Cause:** the architecture is not in any of these servers' model registries.
`--trust-remote-code` does not help — it only covers config and tokenizer
loading, not architecture registration. This is not a GPU or memory problem, so
a bigger instance will not fix it.

**Fix:** use llama.cpp's server (`llama-server -m Terminus-1-Q4_K_M.gguf`) for
an OpenAI-compatible API, or Ollama. Serving through vLLM needs an out-of-tree
plugin; see `integrations/serving/README.md`.

## MLX

**Symptom:** `ModuleNotFoundError: No module named 'mlx'`.

**Cause:** MLX is Apple Silicon only.

**Fix:** run on a Mac. See `integrations/mlx/README.md`.

## OOM on small VMs

**Symptom:** `llama-cli` is killed (exit 137) on a 4 GB VM.

**Cause:** the default context size allocates a large KV cache.

**Fix:** set a smaller context:

```bash
./build/bin/llama-cli -m Terminus-1-Q4_K_M.gguf -c 2048 -st -p "Who are you?" -n 32
```

## Transformers on CPU

**Symptom:** loading the BF16 model OOMs on a 4 GB VM.

**Fix:** use `low_cpu_mem_usage=True`:

```python
model = AutoModelForCausalLM.from_pretrained(
    mid, trust_remote_code=True, dtype=torch.bfloat16, low_cpu_mem_usage=True)
```

This fits the 3.4 GB model in 4 GB of RAM. For faster CPU inference, use the
GGUF path instead.
