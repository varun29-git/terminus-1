#!/usr/bin/env python3
"""Upload Terminus 1 to Hugging Face.

Run from a machine that has the weights and a token with write access to the
target org. The script is idempotent: re-running updates changed files.

    export HF_TOKEN=hf_...
    python scripts/hf_upload.py --repo compactintelligence-ai/terminus-1

Layout produced in the HF repo:

    config.json, model.safetensors, tokenizer*, *.py   (BF16, from model_final)
    Terminus-1-Q4_0.gguf
    Terminus-1-Q4_K_M.gguf
    Terminus-1-Q8_0.gguf
    Terminus-1-BF16.gguf
    README.md                                          (model card)
    LICENSE
"""
import argparse
import os
import sys
from pathlib import Path

from huggingface_hub import HfApi, create_repo

BF16_DIR = Path("/data/identity_rescue_20261212/model_final")
GGUF_DIR = Path("/data/identity_rescue_20261212/gguf")

GGUF_FILES = {
    "q4_0/model.gguf": "Terminus-1-Q4_0.gguf",
    "q4_k_m/model.gguf": "Terminus-1-Q4_K_M.gguf",
    "q8_0/model.gguf": "Terminus-1-Q8_0.gguf",
    "bf16/model.gguf": "Terminus-1-BF16.gguf",
}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo", default="compactintelligence-ai/terminus-1")
    ap.add_argument("--private", action="store_true", default=True)
    ap.add_argument("--public", dest="private", action="store_false")
    ap.add_argument("--card", default="MODEL_CARD.md")
    ap.add_argument("--license", default="LICENSE")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    token = os.environ.get("HF_TOKEN")
    if not token:
        print("HF_TOKEN is not set", file=sys.stderr)
        return 2

    api = HfApi(token=token)

    if not args.dry_run:
        create_repo(args.repo, token=token, private=args.private, exist_ok=True)
        print(f"repo ready: {args.repo} (private={args.private})")

    # BF16 checkpoint: config, weights, tokenizer, custom modeling code.
    bf16_files = sorted(
        p for p in BF16_DIR.iterdir()
        if p.is_file() and p.suffix in {".json", ".safetensors", ".py", ".model", ".txt"}
    )
    for p in bf16_files:
        print(f"upload {p.name} ({p.stat().st_size / 1e9:.2f} GB)")
        if not args.dry_run:
            api.upload_file(
                path_or_fileobj=str(p), path_in_repo=p.name,
                repo_id=args.repo, token=token,
            )

    # GGUF variants.
    for rel, name in GGUF_FILES.items():
        p = GGUF_DIR / rel
        if not p.exists():
            print(f"skip missing {p}", file=sys.stderr)
            continue
        print(f"upload {name} ({p.stat().st_size / 1e9:.2f} GB)")
        if not args.dry_run:
            api.upload_file(
                path_or_fileobj=str(p), path_in_repo=name,
                repo_id=args.repo, token=token,
            )

    # Card and license.
    for src, dst in ((args.card, "README.md"), (args.license, "LICENSE")):
        p = Path(src)
        if p.exists():
            print(f"upload {dst}")
            if not args.dry_run:
                api.upload_file(
                    path_or_fileobj=str(p), path_in_repo=dst,
                    repo_id=args.repo, token=token,
                )

    print("done")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
