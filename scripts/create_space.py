#!/usr/bin/env python3
"""Create and populate the Terminus 1 Hugging Face Space demo.

Note: Gradio/Docker Spaces require a paid plan (PRO for a user account,
Team/Enterprise for an organization). Static Spaces are free but cannot run
a model. Run this once the plan is active.

    python release/create_space.py --space compactintelligence-ai/terminus-1
"""
import argparse
import os
from pathlib import Path

from huggingface_hub import HfApi, create_repo

SRC = Path(__file__).resolve().parent / "local" / "hf_space"

README = """---
title: Terminus 1
emoji: 🧠
colorFrom: indigo
colorTo: purple
sdk: gradio
sdk_version: 4.44.0
app_file: app.py
pinned: false
license: other
license_name: compact-open-model-license-v1.0
short_description: 1.7B multilingual model for English and 8 Indic languages
---

# Terminus 1

1.7B dense multilingual model for English and eight Indic languages,
developed by Compact Intelligence.

- Model: https://huggingface.co/compactintelligence-ai/Terminus-1
- GGUF: https://huggingface.co/compactintelligence-ai/Terminus-1-GGUF
- Code: https://github.com/varun29-git/terminus-1
"""


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--space", default="compactintelligence-ai/terminus-1")
    args = ap.parse_args()

    token = os.environ.get("HF_TOKEN") or Path(
        os.path.expanduser("~/.cache/huggingface/token")).read_text().strip()
    api = HfApi(token=token)

    create_repo(args.space, repo_type="space", space_sdk="gradio",
                token=token, exist_ok=True)
    print(f"space ready: {args.space}")

    api.upload_file(path_or_fileobj=str(SRC / "app.py"),
                    path_in_repo="app.py", repo_id=args.space,
                    repo_type="space", token=token)
    api.upload_file(path_or_fileobj=str(SRC / "requirements.txt"),
                    path_in_repo="requirements.txt", repo_id=args.space,
                    repo_type="space", token=token)
    api.upload_file(path_or_fileobj=README.encode(),
                    path_in_repo="README.md", repo_id=args.space,
                    repo_type="space", token=token)
    print("uploaded app.py, requirements.txt, README.md")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
