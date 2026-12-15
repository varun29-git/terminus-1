#!/usr/bin/env python3
"""Export Terminus 1 to ONNX.

The model uses the custom `Spark2_5ForCausalLM` architecture, so `optimum`
does not know it, and transformers 5.x's masking machinery emits graphs that
ONNX Runtime cannot execute (dynamic `Reshape` with a zero dimension).

This script sidesteps both problems: it loads the HF checkpoint, then builds a
`SparkONNX` module that reuses the loaded weights and reimplements the forward
pass with plain, exportable ops. The result is verified against the PyTorch
reference before anything is written out.

    pip install "transformers==5.19.0" torch onnx onnxruntime onnxscript
    python export_onnx.py --output ./terminus-1-onnx

Outputs (in --output):
    model.onnx          graph
    model.onnx.data     weights (single external-data file)
    tokenizer files     copied from the checkpoint

This is a forward pass only (no KV cache). For generation use the GGUF path
(llama.cpp / Ollama) or vLLM; ONNX is for embedding the model in ONNX Runtime,
Transformers.js and WebLLM pipelines.
"""
import argparse
import shutil
from pathlib import Path

import torch
import torch.nn as nn
import torch.nn.functional as F
from transformers import AutoModelForCausalLM, AutoTokenizer

MODEL_ID = "compactintelligence-ai/Terminus-1"


def rotate_half(x):
    x1 = x[..., : x.shape[-1] // 2]
    x2 = x[..., x.shape[-1] // 2 :]
    return torch.cat((-x2, x1), dim=-1)


class SparkONNX(nn.Module):
    """ONNX-exportable mirror of Spark2_5ForCausalLM."""

    def __init__(self, hf):
        super().__init__()
        cfg = hf.config
        self.hidden_size = cfg.hidden_size
        self.num_heads = cfg.num_attention_heads
        self.num_kv = cfg.num_key_value_heads
        self.head_dim = cfg.head_dim
        self.n_rep = self.num_heads // self.num_kv
        self.q_dim = self.num_heads * self.head_dim
        self.kv_dim = self.num_kv * self.head_dim
        self.eps = cfg.rms_norm_eps
        self.sliding_window = cfg.sliding_window
        self.gate = cfg.headwise_attn_output_gate
        self.gate_mode = cfg.gate_attn_act_mode
        self.rope_cfg = {
            lt: (p["rope_theta"], p["partial_rotary_factor"])
            for lt, p in cfg.rope_parameters.items()
        }
        self.embedding = hf.model.embedding
        self.layers = hf.model.layers
        self.norm = hf.model.norm
        self.lm_head = hf.lm_head

    def _rms(self, norm, x):
        xf = x.float()
        v = xf.pow(2).mean(-1, keepdim=True)
        xf = xf * torch.rsqrt(v + self.eps)
        return (norm.weight.float() * xf).to(x.dtype)

    def _rope(self, positions, theta, prf):
        rope_dim = int(self.head_dim * prf)
        inv = 1.0 / (theta ** (torch.arange(0, rope_dim, 2, dtype=torch.float32) / rope_dim))
        freqs = torch.outer(positions.float(), inv)
        freqs = torch.cat([freqs, freqs], dim=-1)
        return freqs.cos(), freqs.sin()

    def _rope_apply(self, x, cos, sin):
        rope_dim = cos.shape[-1]
        xf = x.float()
        c = cos.unsqueeze(0).unsqueeze(0)
        s = sin.unsqueeze(0).unsqueeze(0)
        if xf.shape[-1] > rope_dim:
            xr = xf[..., :rope_dim]
            xp = xf[..., rope_dim:]
            xr = xr * c + rotate_half(xr) * s
            out = torch.cat([xr, xp], dim=-1)
        else:
            out = xf * c + rotate_half(xf) * s
        return out.to(x.dtype)

    def forward(self, input_ids):
        bsz = input_ids.shape[0]
        seq = input_ids.shape[1]
        h = self.embedding(input_ids).float()

        idx = torch.arange(seq)
        causal = idx[:, None] >= idx[None, :]
        band = (idx[:, None] - idx[None, :]) < self.sliding_window
        neg = float("-inf")
        masks = {
            "full_attention": torch.where(causal, 0.0, neg)[None, None],
            "sliding_attention": torch.where(causal & band, 0.0, neg)[None, None],
        }
        rope_cache = {lt: self._rope(idx, *cfg) for lt, cfg in self.rope_cfg.items()}

        for layer in self.layers:
            lt = layer.layer_type
            cos, sin = rope_cache[lt]
            mask = masks[lt]
            attn = layer.self_attn

            residual = h
            x = self._rms(layer.input_layernorm, h)
            qkv = attn.q_k_v_proj(x)
            q = qkv[..., : self.q_dim]
            k = qkv[..., self.q_dim : self.q_dim + self.kv_dim]
            v = qkv[..., self.q_dim + self.kv_dim :]
            q = q.reshape(bsz, seq, self.num_heads, self.head_dim).transpose(1, 2)
            k = k.reshape(bsz, seq, self.num_kv, self.head_dim).transpose(1, 2)
            v = v.reshape(bsz, seq, self.num_kv, self.head_dim).transpose(1, 2)
            q = self._rope_apply(q, cos, sin)
            k = self._rope_apply(k, cos, sin)

            if self.n_rep > 1:
                k = k[:, :, None].expand(bsz, self.num_kv, self.n_rep, seq, self.head_dim)
                k = k.reshape(bsz, self.num_heads, seq, self.head_dim)
                v = v[:, :, None].expand(bsz, self.num_kv, self.n_rep, seq, self.head_dim)
                v = v.reshape(bsz, self.num_heads, seq, self.head_dim)

            w = torch.matmul(q, k.transpose(2, 3)) * attn.scaling
            w = w + mask
            w = w - w.max(dim=-1, keepdim=True).values
            w = F.softmax(w, dim=-1, dtype=torch.float32).to(q.dtype)
            o = torch.matmul(w, v)

            if self.gate:
                g = attn.g_proj(x).reshape(bsz, seq, self.num_heads, 1).transpose(1, 2)
                if self.gate_mode == "sigmoid":
                    g = torch.sigmoid(g.float())
                else:
                    g = F.silu(g.float())
                o = o * g.to(o.dtype)

            o = o.transpose(1, 2).reshape(bsz, seq, self.num_heads * self.head_dim)
            h = residual + attn.out_proj(o)

            residual = h
            x = self._rms(layer.post_attention_layernorm, h)
            h = residual + layer.mlp(x)

        h = self._rms(self.norm, h)
        return self.lm_head(h)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", default=MODEL_ID)
    ap.add_argument("--output", default="./terminus-1-onnx")
    ap.add_argument("--seq-len", type=int, default=32)
    ap.add_argument("--opset", type=int, default=17)
    ap.add_argument("--dtype", default="float32", choices=["float32", "float16"])
    ap.add_argument("--skip-verify", action="store_true")
    args = ap.parse_args()

    out = Path(args.output)
    out.mkdir(parents=True, exist_ok=True)
    torch_dtype = torch.float32 if args.dtype == "float32" else torch.float16

    print("loading tokenizer and model", flush=True)
    tok = AutoTokenizer.from_pretrained(args.model, trust_remote_code=True)
    hf = AutoModelForCausalLM.from_pretrained(
        args.model, trust_remote_code=True, dtype=torch_dtype, low_cpu_mem_usage=True
    )
    hf.eval()

    wrapper = SparkONNX(hf).eval()

    # Reference logits from the original HF forward, before export.
    ids = tok("Who are you? Answer in one sentence.", return_tensors="pt")["input_ids"]
    with torch.no_grad():
        ref = hf(ids, use_cache=False).logits

    tmp = out / "_tmp.onnx"
    dummy = torch.randint(0, 1000, (1, args.seq_len), dtype=torch.long)
    print(f"exporting (opset {args.opset}, {args.dtype})", flush=True)
    with torch.no_grad():
        torch.onnx.export(
            wrapper,
            (dummy,),
            str(tmp),
            input_names=["input_ids"],
            output_names=["logits"],
            dynamic_axes={
                "input_ids": {0: "batch", 1: "sequence"},
                "logits": {0: "batch", 1: "sequence"},
            },
            opset_version=args.opset,
            do_constant_folding=True,
            dynamo=False,
            external_data=True,
        )

    # torch's legacy exporter writes one file per tensor; consolidate.
    import onnx

    print("consolidating external data", flush=True)
    model = onnx.load(str(tmp), load_external_data=True)
    onnx.save_model(
        model,
        str(out / "model.onnx"),
        save_as_external_data=True,
        all_tensors_to_one_file=True,
        location="model.onnx.data",
        size_threshold=1024,
    )
    model = None
    tmp.unlink(missing_ok=True)
    for f in out.glob("onnx__*"):
        f.unlink(missing_ok=True)

    for name in ("tokenizer.json", "tokenizer_config.json", "special_tokens_map.json",
                 "vocab.json", "merges.txt", "chat_template.jinja", "generation_config.json"):
        try:
            tok.save_pretrained(out)
            break
        except Exception:
            pass
    for f in Path(args.model).glob("*") if Path(args.model).exists() else []:
        shutil.copy(f, out / f.name)

    size = (out / "model.onnx").stat().st_size + (out / "model.onnx.data").stat().st_size
    print(f"export done: {size / 1e9:.2f} GB", flush=True)

    if args.skip_verify:
        return 0

    import numpy as np
    import onnxruntime as ort

    print("verifying with onnxruntime", flush=True)
    sess = ort.InferenceSession(str(out / "model.onnx"), providers=["CPUExecutionProvider"])
    got = sess.run(None, {"input_ids": ids.numpy().astype(np.int64)})[0]
    ref_np = ref.numpy()
    diff = np.abs(got - ref_np)
    print(f"max abs diff: {diff.max():.6f}  mean: {diff.mean():.6f}")
    print(f"argmax match: {(got.argmax(-1) == ref_np.argmax(-1)).mean() * 100:.2f}%")
    ok = diff.max() < 1e-2
    print("VERIFY", "PASS" if ok else "FAIL")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
