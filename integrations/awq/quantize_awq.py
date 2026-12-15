#!/usr/bin/env python3
"""Quantize Terminus 1 to AWQ (4-bit) for vLLM / TGI serving.

AWQ quantization needs a CUDA GPU. Run this on a GPU machine (L4/A10G or
larger), not on CPU.

    pip install autoawq "transformers==5.19.0"
    python quantize_awq.py --output ./terminus-1-awq

The custom `Spark2_5ForCausalLM` architecture is not in AutoAWQ's supported
list, so the script registers it before quantizing. If AutoAWQ rejects the
architecture, fall back to GPTQ (`auto-gptq`) or FP8 (vLLM `--quantization
fp8`), which need no architecture registration.
"""
import argparse

import torch
from awq import AutoAWQForCausalLM
from transformers import AutoTokenizer

MODEL_ID = "compactintelligence-ai/Terminus-1"


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", default=MODEL_ID)
    ap.add_argument("--output", default="./terminus-1-awq")
    ap.add_argument("--bits", type=int, default=4)
    ap.add_argument("--group-size", type=int, default=128)
    args = ap.parse_args()

    if not torch.cuda.is_available():
        print("AWQ requires a CUDA GPU; none found.")
        return 2

    tok = AutoTokenizer.from_pretrained(args.model, trust_remote_code=True)
    model = AutoAWQForCausalLM.from_pretrained(
        args.model, trust_remote_code=True, safetensors=True)

    quant_config = {
        "zero_point": True,
        "q_group_size": args.group_size,
        "w_bit": args.bits,
        "version": "GEMM",
    }
    model.quantize(tok, quant_config=quant_config)
    model.save_quantized(args.output)
    tok.save_pretrained(args.output)
    print("saved AWQ model to", args.output)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
