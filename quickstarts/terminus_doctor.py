#!/usr/bin/env python3
"""terminus-doctor — check that Terminus 1 actually runs on this machine.

Terminus 1 fails in ways that look like success. The wrong transformers
version loads without error and then generates `IIIIII…`. Thinking mode
returns an empty string because the token budget went to the reasoning block.
Neither raises an exception, so you find out by reading the output carefully.

This script runs the checks a person would otherwise do by hand, and tells you
exactly what to fix.

    python terminus_doctor.py                 # auto-detect what is installed
    python terminus_doctor.py --ollama        # check the Ollama model
    python terminus_doctor.py --gguf FILE     # check a GGUF file
    python terminus_doctor.py --hf            # check the transformers path

Exit code 0 means every check passed.
"""
from __future__ import annotations

import argparse
import json
import platform
import re
import shutil
import subprocess
import sys
import urllib.error
import urllib.request

HF_REPO = "compactintelligence-ai/Terminus-1"
OLLAMA_MODEL = "hf.co/compactintelligence-ai/Terminus-1-GGUF:Q4_K_M"
OLLAMA_URL = "http://localhost:11434"

# transformers versions known to break, and how they break.
KNOWN_BAD = {
    "4": "cannot load the tokenizer (TokenizersBackend missing)",
    "5.27": "loads but generates garbage (IIII…)",
}

results: list[tuple[str, bool, str, str]] = []


def record(name: str, ok: bool, detail: str = "", fix: str = "") -> None:
    results.append((name, ok, detail, fix))
    mark = "PASS" if ok else "FAIL"
    print(f"  [{mark}] {name}" + (f" — {detail}" if detail else ""))
    if not ok and fix:
        for line in fix.strip().splitlines():
            print(f"         {line}")


def section(title: str) -> None:
    print(f"\n{title}")


# ---------------------------------------------------------------------------
# Environment
# ---------------------------------------------------------------------------

def check_python() -> None:
    major, minor = sys.version_info[:2]
    ok = (major, minor) >= (3, 10)
    record(
        "Python >= 3.10", ok, f"found {major}.{minor}",
        "transformers 5.x requires Python 3.10 or newer.\n"
        "Install a newer Python, or use the GGUF path which has no such limit.",
    )


def check_transformers() -> str | None:
    try:
        import transformers
    except ImportError:
        record(
            "transformers installed", False, "not installed",
            "pip install -r requirements/transformers.txt",
        )
        return None

    version = transformers.__version__
    for prefix, why in KNOWN_BAD.items():
        if version.startswith(prefix):
            record(
                f"transformers version ({version})", False, why,
                "pip install 'transformers==5.19.0'",
            )
            return version

    record("transformers version", True, version)
    if version != "5.19.0":
        print(f"         note: 5.19.0 is the verified version; {version} is untested")
    return version


def check_ollama() -> bool:
    try:
        with urllib.request.urlopen(f"{OLLAMA_URL}/api/tags", timeout=3) as r:
            tags = json.loads(r.read().decode())
    except Exception:
        record(
            "Ollama reachable", False, f"nothing at {OLLAMA_URL}",
            "Start it with `ollama serve`, or install from https://ollama.com",
        )
        return False

    names = [m.get("name", "") for m in tags.get("models", [])]
    record("Ollama reachable", True, f"{len(names)} model(s)")

    match = next((n for n in names if n.removesuffix(":latest") == OLLAMA_MODEL.removesuffix(":latest")), None)
    if not match:
        record(
            "Terminus 1 pulled", False, "not in the Ollama model list",
            f"ollama pull {OLLAMA_MODEL}",
        )
        return False
    record("Terminus 1 pulled", True, match)
    return True


def check_gguf(path: str) -> bool:
    import os

    if not os.path.exists(path):
        record("GGUF file exists", False, path, "Download it from the Terminus-1-GGUF repo.")
        return False
    size = os.path.getsize(path) / 1e9
    record("GGUF file exists", True, f"{size:.2f} GB")

    with open(path, "rb") as f:
        magic = f.read(4)
    ok = magic == b"GGUF"
    record(
        "GGUF header valid", ok, magic.decode("latin-1", "replace"),
        "The file is not a GGUF. Re-download it; the transfer may have been truncated.",
    )
    return ok


# ---------------------------------------------------------------------------
# Behaviour
# ---------------------------------------------------------------------------

def _ollama_chat(prompt: str, think: bool = False, max_tokens: int = 256) -> str:
    payload = {
        "model": OLLAMA_MODEL,
        "messages": [{"role": "user", "content": prompt}],
        "think": think,
        "stream": False,
        "options": {"temperature": 0, "num_predict": max_tokens},
    }
    req = urllib.request.Request(
        f"{OLLAMA_URL}/api/chat",
        data=json.dumps(payload).encode(),
        method="POST",
    )
    req.add_header("Content-Type", "application/json")
    with urllib.request.urlopen(req, timeout=180) as r:
        data = json.loads(r.read().decode())
    return (data.get("message") or {}).get("content") or ""


def _looks_like_garbage(text: str) -> bool:
    """Catch the transformers 5.27 failure mode: a wall of one repeated token."""
    if len(text) < 20:
        return False
    for token in set(text.split()):
        if len(token) > 8 and text.count(token) > 5:
            return True
    return bool(re.fullmatch(r"(.)\1{20,}", text.strip()))


def check_identity(chat) -> None:
    try:
        out = chat("Who are you? Answer in one sentence.")
    except Exception as exc:
        record("Identity check", False, f"request failed: {exc}", "")
        return

    if not out.strip():
        record(
            "Identity check", False, "empty response",
            "Thinking mode consumed the whole token budget. Disable it:\n"
            "  Ollama:  \"think\": false\n"
            "  transformers: enable_thinking=False in apply_chat_template",
        )
        return

    if _looks_like_garbage(out):
        record(
            "Identity check", False, f"repeated-token output: {out[:40]!r}",
            "This is the transformers 5.27 failure mode.\n"
            "pip install 'transformers==5.19.0'",
        )
        return

    named = "terminus" in out.lower()
    record(
        "Identity check", named,
        out.strip().replace("\n", " ")[:90],
        "The model should identify as Terminus 1 by Compact Intelligence.\n"
        "If it does not, the checkpoint or chat template is wrong.",
    )


def check_thinking(chat) -> None:
    """Thinking mode must still produce an answer, not just a reasoning block."""
    try:
        out = chat("What is 17 times 23? Reply with the number.", think=True, max_tokens=1024)
    except Exception as exc:
        record("Thinking mode", False, f"request failed: {exc}", "")
        return

    if not out.strip():
        record(
            "Thinking mode", False, "empty answer",
            "The reasoning block used the whole budget. Raise max_tokens to 1024+.",
        )
        return

    correct = "391" in out
    record(
        "Thinking mode", correct,
        f"{'correct' if correct else 'wrong'}: {out.strip().replace(chr(10), ' ')[:70]}",
        "17 × 23 = 391. A wrong answer here means the model is not running correctly.",
    )


def check_multilingual(chat) -> None:
    try:
        out = chat("आप कौन हैं? एक वाक्य में बताइए।")
    except Exception as exc:
        record("Hindi check", False, f"request failed: {exc}", "")
        return

    devanagari = sum(1 for c in out if "\u0900" <= c <= "\u097f")
    ok = devanagari > 10
    record(
        "Hindi check", ok,
        f"{devanagari} Devanagari characters",
        "The reply should be in Devanagari. If it is English, the chat template\n"
        "or the tokenizer is wrong.",
    )


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def main() -> int:
    global OLLAMA_MODEL
    ap = argparse.ArgumentParser(description="Check that Terminus 1 runs correctly.")
    ap.add_argument("--ollama", action="store_true", help="check the Ollama model")
    ap.add_argument("--ollama-model", default=OLLAMA_MODEL, help="exact Ollama model ID to check")
    ap.add_argument("--gguf", metavar="FILE", help="check a GGUF file")
    ap.add_argument("--hf", action="store_true", help="check the transformers path")
    args = ap.parse_args()
    OLLAMA_MODEL = args.ollama_model

    print("Terminus 1 doctor")
    print(f"  {platform.system()} {platform.machine()}, Python {sys.version.split()[0]}")

    section("Environment")
    check_python()

    mode = "ollama" if args.ollama else "gguf" if args.gguf else "hf" if args.hf else None
    if mode is None:
        mode = "ollama" if shutil.which("ollama") else "hf"
        print(f"  (auto-detected: {mode})")

    if mode == "hf":
        check_transformers()
    elif mode == "gguf":
        check_gguf(args.gguf)
    else:
        if not check_ollama():
            return _summary()

    section("Behaviour")
    if mode == "ollama":
        chat = _ollama_chat
    elif mode == "gguf":
        chat = _gguf_chat(args.gguf)
    else:
        chat = _hf_chat()

    if chat is None:
        return _summary()

    check_identity(chat)
    check_thinking(chat)
    check_multilingual(chat)
    return _summary()


def _gguf_chat(path: str):
    """Return a chat function backed by llama-cpp-python, or None."""
    try:
        from llama_cpp import Llama
    except ImportError:
        record(
            "llama-cpp-python installed", False, "not installed",
            "pip install llama-cpp-python\n"
            "Or run the same checks against Ollama:  python terminus_doctor.py --ollama",
        )
        return None

    try:
        llm = Llama(model_path=path, n_ctx=4096, verbose=False)
    except Exception as exc:
        record("GGUF loads", False, str(exc)[:120], "The file may be corrupt or incomplete.")
        return None
    record("GGUF loads", True, path)

    def chat(prompt: str, think: bool = False, max_tokens: int = 256) -> str:
        out = llm.create_chat_completion(
            messages=[{"role": "user", "content": prompt}],
            max_tokens=max_tokens,
            temperature=0,
        )
        return (out["choices"][0]["message"].get("content") or "")

    return chat


def _hf_chat():
    """Return a chat function backed by transformers, or None if it cannot load."""
    try:
        import torch
        from transformers import AutoModelForCausalLM, AutoTokenizer
    except ImportError as exc:
        record("transformers importable", False, str(exc), "pip install -r requirements/transformers.txt")
        return None

    try:
        tok = AutoTokenizer.from_pretrained(HF_REPO, trust_remote_code=True)
        model = AutoModelForCausalLM.from_pretrained(
            HF_REPO, trust_remote_code=True, dtype="bfloat16", device_map="auto"
        )
        model.eval()
    except Exception as exc:
        record("Model loads", False, str(exc)[:120], "Check the transformers version above.")
        return None
    record("Model loads", True, HF_REPO)

    def chat(prompt: str, think: bool = False, max_tokens: int = 256) -> str:
        messages = [{"role": "user", "content": prompt}]
        text = tok.apply_chat_template(
            messages, tokenize=False, add_generation_prompt=True, enable_thinking=think
        )
        inputs = tok(text, return_tensors="pt").to(model.device)
        with torch.no_grad():
            out = model.generate(
                **inputs, max_new_tokens=max_tokens, do_sample=False,
                pad_token_id=tok.pad_token_id or tok.eos_token_id,
            )
        return tok.decode(out[0][inputs["input_ids"].shape[1]:], skip_special_tokens=True)

    return chat


def _summary() -> int:
    passed = sum(1 for _, ok, _, _ in results if ok)
    total = len(results)
    print(f"\n{passed}/{total} checks passed")
    if passed == total:
        print("Terminus 1 is working correctly on this machine.")
        return 0
    print("Some checks failed. Fixes are listed above.")
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
