#!/usr/bin/env python3
"""Dynamic int8 quantization of the exported Terminus 1 ONNX graph.

    python quantize_onnx.py --input ./terminus-1-onnx --output ./terminus-1-onnx-int8

Dynamic quantization turns the MatMul/Gemm weights into int8 and computes the
activation scale at run time. It needs no calibration data, which is why it is
the right default for a 6.8 GB float32 graph. It is lossy: validate the result
before publishing it.
"""
import argparse
import shutil
from pathlib import Path

import numpy as np
import onnx
import onnxruntime as ort
from onnxruntime.quantization import QuantType, quantize_dynamic
from transformers import AutoTokenizer


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--input", default="./terminus-1-onnx")
    ap.add_argument("--output", default="./terminus-1-onnx-int8")
    ap.add_argument("--model-id", default="compactintelligence-ai/Terminus-1")
    ap.add_argument("--weight-type", default="quint8", choices=["qint8", "quint8"])
    ap.add_argument("--per-channel", action="store_true")
    ap.add_argument("--reduce-range", action="store_true")
    args = ap.parse_args()

    src = Path(args.input)
    dst = Path(args.output)
    dst.mkdir(parents=True, exist_ok=True)

    print("quantizing", flush=True)
    quantize_dynamic(
        model_input=str(src / "model.onnx"),
        model_output=str(dst / "model.onnx"),
        weight_type=QuantType.QInt8 if args.weight_type == "qint8" else QuantType.QUInt8,
        op_types_to_quantize=["MatMul", "Gemm"],
        per_channel=args.per_channel,
        reduce_range=args.reduce_range,
        use_external_data_format=True,
        extra_options={"EnableSubgraph": False},
    )

    for f in src.iterdir():
        if f.name.startswith("model.onnx"):
            continue
        if f.is_file():
            shutil.copy(f, dst / f.name)

    total = sum(f.stat().st_size for f in dst.iterdir() if f.is_file())
    print(f"int8 size: {total / 1e9:.2f} GB", flush=True)

    print("verifying", flush=True)
    tok = AutoTokenizer.from_pretrained(args.model_id, trust_remote_code=True)
    ids = tok("Who are you? Answer in one sentence.", return_tensors="np")["input_ids"].astype(np.int64)

    fp32 = ort.InferenceSession(str(src / "model.onnx"), providers=["CPUExecutionProvider"])
    int8 = ort.InferenceSession(str(dst / "model.onnx"), providers=["CPUExecutionProvider"])
    a = fp32.run(None, {"input_ids": ids})[0]
    b = int8.run(None, {"input_ids": ids})[0]

    diff = np.abs(a - b)
    print(f"max abs diff: {diff.max():.4f}  mean: {diff.mean():.6f}")
    print(f"argmax match: {(a.argmax(-1) == b.argmax(-1)).mean() * 100:.2f}%")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
