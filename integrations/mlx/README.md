# MLX (Apple Silicon)

MLX is Apple's array framework for Apple Silicon. `mlx-lm` runs LLMs on the
GPU through Metal. Terminus 1 uses the custom `Spark2_5` architecture, so the
port adds a model file to `mlx-lm` and converts the weights.

## Status

| Step | Result |
|---|---|
| `spark2_5.py` model file | ✅ written, forward + cache verified |
| Weight conversion | ✅ `mlx_lm.convert` renames `model.embedding` → `model.embed_tokens` |
| Inference | ✅ correct identity: "I'm Terminus 1, an AI assistant developed by Compact Intelligence." |
| Speed | ✅ runs on Apple Silicon GPU (Metal) |

## Install and run

On an Apple Silicon Mac, create a dedicated Python environment and install the
verified runtime versions.

```sh
python3 -m venv .venv
source .venv/bin/activate
pip install "mlx-lm==0.32.2" "transformers==5.19.0"
mlx_lm.generate --model compactintelligence-ai/Terminus-1-MLX-4bit \
  --trust-remote-code --prompt "Who are you?" --max-tokens 256
```

The model includes its architecture implementation as `spark2_5.py` and declares
it through `model_file` in its configuration. Review that file before enabling
`--trust-remote-code`. The loader handles the model inside this environment.

For a direct response in Python, apply the shipped chat template.

```python
from mlx_lm import load, generate

model, tokenizer = load(
    "compactintelligence-ai/Terminus-1-MLX-4bit",
    tokenizer_config={"trust_remote_code": True},
    trust_remote_code=True,
)
prompt = tokenizer.apply_chat_template(
    [{"role": "user", "content": "भारत की राजधानी क्या है?"}],
    tokenize=False, add_generation_prompt=True, enable_thinking=False,
)
print(generate(model, tokenizer, prompt=prompt, max_tokens=256))
```

The same loader supports the 8-bit and BF16 repository variants. The 4-bit
artifact was checked on an Apple M2 for English, Hindi and arithmetic after
repairing architecture discovery and quantized embedding key conversion.

## Convert the weights

```bash
mlx_lm.convert \
  --hf-path compactintelligence-ai/Terminus-1 \
  --mlx-path ./terminus-1-mlx \
  --trust-remote-code
```

## Run

```bash
mlx_lm.generate \
  --model ./terminus-1-mlx \
  --prompt "Who are you?" \
  --max-tokens 128
```

Or in Python:

```python
from mlx_lm import load, generate

model, tok = load("./terminus-1-mlx")
prompt = tok.apply_chat_template(
    [{"role": "user", "content": "Who are you?"}],
    tokenize=False, add_generation_prompt=True, enable_thinking=False)
print(generate(model, tok, prompt=prompt, max_tokens=128))
```

## Quantize

```bash
mlx_lm.convert \
  --hf-path compactintelligence-ai/Terminus-1 \
  --mlx-path ./terminus-1-mlx-4bit \
  --quantize --q-bits 4 --trust-remote-code
```

## Architecture notes

- Fused QKV projection (`q_k_v_proj`), split into Q/K/V in the model file.
- Headwise attention output gate (`g_proj`, sigmoid).
- Partial RoPE: 0.25 of the head dim on full-attention layers, 1.0 on
  sliding-attention layers.
- Alternating sliding-window (512) and full attention layers.
- GELU MLP, untied embeddings.

## Upstream contribution

To ship this in `mlx-lm` itself, open a PR to
[`ml-explore/mlx-lm`](https://github.com/ml-explore/mlx-lm) adding
`mlx_lm/models/spark2_5.py`. The file in this directory is the candidate.

## Quantised builds

Published as separate repos, because `mlx_lm`'s loader calls
`snapshot_download(repo_id)` and returns the repo root — it has no subfolder
parameter. Putting quants in subdirectories would make
`--model compactintelligence-ai/Terminus-1-MLX` download all 6 GB and load the
BF16 weights.

| Repo | Size | Peak memory |
|---|---:|---:|
| `Terminus-1-MLX-4bit` | 917 MB | 1.06 GB |
| `Terminus-1-MLX-8bit` | 1.7 GB | 1.92 GB |
| `Terminus-1-MLX` (BF16) | 3.4 GB | 3.5 GB |

Convert with:

```bash
mlx_lm.convert --hf-path <bf16-dir> --mlx-path ./out -q --q-bits 4
```

`-q` is required; `--q-bits` alone is silently ignored and produces an
unquantised copy.

Both builds pass the identity check ("I'm Terminus 1, an AI assistant developed
by Compact Intelligence") under greedy decoding. They are quantised, not
bit-identical to BF16.
