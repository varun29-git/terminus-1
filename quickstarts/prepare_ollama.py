#!/usr/bin/env python3
"""Prepare a licensed Ollama package from an exact released GGUF. No publication."""
import argparse
import hashlib
import json
from pathlib import Path


ARTIFACTS = {
    "Q4_K_M": (1296676544, "c67ce84464c73090ed1d0feceef1ced5b16b582f335180b304c2581555aa7ca4"),
    "Q4_0": (1224767168, "adb14ffda41897ebdc2299b4a8c7b44396b24b68a04755ef0d319cd9bba492e4"),
    "Q8_0": (1944319680, "ef7b1cbd8db84469f8c70ab1a7c01c42601c450dc71023bbaf0d3e01bed97313"),
}


def sha256(path):
    digest = hashlib.sha256()
    with path.open("rb") as source:
        for block in iter(lambda: source.read(8 * 1024**2), b""):
            digest.update(block)
    return digest.hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--gguf", required=True, type=Path)
    parser.add_argument("--quantization", choices=ARTIFACTS, default="Q4_K_M")
    parser.add_argument("--output", required=True, type=Path,
                        help="new package directory outside the source repository")
    args = parser.parse_args()
    repo = Path(__file__).resolve().parents[1]
    output = args.output.resolve()
    if output == repo or repo in output.parents:
        parser.error("Generated packages and receipts must stay outside the repository.")
    gguf = args.gguf.resolve(strict=True)
    size, expected = ARTIFACTS[args.quantization]
    if gguf.stat().st_size != size or sha256(gguf) != expected:
        parser.error("GGUF does not match the released artifact. Refusing to package it.")
    license_path = repo / "LICENSE"
    license_text = license_path.read_text()
    if '"""' in license_text:
        parser.error("License requires an explicit multiline escaping review.")
    output.mkdir(parents=True, exist_ok=False)
    source = (repo / "quickstarts/Ollama.Modelfile").read_text()
    lines = source.splitlines()
    assert lines[0] == "FROM ./Terminus-1-Q4_K_M.gguf"
    lines[0] = "FROM " + json.dumps(str(gguf), ensure_ascii=False)
    modelfile = "\n".join(lines).rstrip() + '\n\nLICENSE """' + license_text + '"""\n'
    (output / "Modelfile").write_text(modelfile)
    receipt = {
        "source_repo": "compactintelligence-ai/Terminus-1-GGUF",
        "source_file": f"Terminus-1-{args.quantization}.gguf",
        "source_sha256": expected, "source_bytes": size,
        "quantization": args.quantization, "initial_context": 8192,
        "license_sha256": sha256(license_path),
        "modelfile_sha256": sha256(output / "Modelfile"),
        "publication_status": "local_preparation_only",
    }
    (output / "RELEASE.json").write_text(json.dumps(receipt, indent=2) + "\n")
    print("Prepared", output)


if __name__ == "__main__":
    main()
