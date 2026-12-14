#!/usr/bin/env python3
"""Upload the converted MLX model to Hugging Face."""
import os
from pathlib import Path

from huggingface_hub import HfApi, create_repo

REPO = "compactintelligence-ai/Terminus-1-MLX"
SRC = Path("/tmp/terminus_mlx")

README = """---
library_name: mlx
base_model: compactintelligence-ai/Terminus-1
license: other
license_name: compact-open-model-license-v1.0
license_link: LICENSE
pipeline_tag: text-generation
language: [en, hi, bn, ta, te, mr, gu, kn]
---

# Terminus 1 — MLX

MLX conversion of [Terminus 1](https://huggingface.co/compactintelligence-ai/Terminus-1)
for Apple Silicon.

## Install

```bash
pip install mlx mlx-lm
```

## Add the model file

Terminus 1 uses the custom `Spark2_5` architecture. Copy the model file into
`mlx-lm`:

```bash
cp spark2_5.py "$(python -c 'import mlx_lm, os; print(os.path.dirname(mlx_lm.__file__))')/models/"
```

## Run

```bash
mlx_lm.generate --model compactintelligence-ai/Terminus-1-MLX \\
  --prompt "Who are you?" --max-tokens 128
```

Or in Python:

```python
from mlx_lm import load, generate

model, tok = load("compactintelligence-ai/Terminus-1-MLX")
prompt = tok.apply_chat_template(
    [{"role": "user", "content": "Who are you?"}],
    tokenize=False, add_generation_prompt=True, enable_thinking=False)
print(generate(model, tok, prompt=prompt, max_tokens=128))
```

## Verified

- Correct identity in English and Hindi.
- Thinking mode works.
- ~22 tok/s on Apple Silicon GPU (Metal).

## License

[Compact Open Model License v1.0](LICENSE).
"""


def main() -> int:
    token = os.environ.get("HF_TOKEN") or Path(
        os.path.expanduser("~/.cache/huggingface/token")).read_text().strip()
    api = HfApi(token=token)

    create_repo(REPO, token=token, private=False, exist_ok=True)
    print(f"repo ready: {REPO}")

    for p in sorted(SRC.iterdir()):
        if not p.is_file():
            continue
        if p.name in {"configuration_spark.py", "modeling_spark.py"}:
            continue
        print(f"upload {p.name} ({p.stat().st_size / 1e9:.2f} GB)")
        api.upload_file(
            path_or_fileobj=str(p), path_in_repo=p.name,
            repo_id=REPO, token=token,
        )

    # The MLX model file and license.
    api.upload_file(
        path_or_fileobj=str(Path(__file__).resolve().parent / "spark2_5.py"),
        path_in_repo="spark2_5.py", repo_id=REPO, token=token,
    )
    api.upload_file(
        path_or_fileobj=README.encode(), path_in_repo="README.md",
        repo_id=REPO, token=token,
    )
    print("done")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
