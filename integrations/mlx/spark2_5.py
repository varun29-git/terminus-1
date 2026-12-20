# Copyright © 2026 Compact Intelligence
"""MLX implementation of the Spark2_5 architecture (Terminus 1).

Ported from the Hugging Face `modeling_spark.py`. The architecture is a dense
decoder with:

  * fused QKV projection (`q_k_v_proj`)
  * headwise attention output gate (`g_proj`, sigmoid)
  * grouped-query attention (8 query heads, 2 KV heads, head_dim 256)
  * partial rotary embeddings (0.25 of the head dim on full-attention layers,
    1.0 on sliding-attention layers)
  * alternating sliding-window (512) and full attention layers
  * GELU MLP (not SwiGLU)
  * untied input/output embeddings
"""

from dataclasses import dataclass
from typing import Any, Dict, List, Optional

import mlx.core as mx
import mlx.nn as nn

from mlx_lm.models.base import BaseModelArgs, create_attention_mask, scaled_dot_product_attention


@dataclass
class ModelArgs(BaseModelArgs):
    model_type: str
    hidden_size: int
    num_hidden_layers: int
    intermediate_size: int
    num_attention_heads: int
    num_key_value_heads: int
    head_dim: int
    rms_norm_eps: float
    vocab_size: int
    tie_word_embeddings: bool
    hidden_act: str = "gelu"
    layer_types: Optional[List[str]] = None
    sliding_window: Optional[int] = None
    rope_parameters: Optional[Dict[str, Dict[str, Any]]] = None
    headwise_attn_output_gate: bool = True
    gate_attn_act_mode: str = "sigmoid"
    attention_bias: bool = False
    mlp_bias: bool = False
    max_position_embeddings: int = 1048576

    def __post_init__(self):
        if self.layer_types is None:
            self.layer_types = ["full_attention"] * self.num_hidden_layers
        if self.rope_parameters is None:
            self.rope_parameters = {
                "full_attention": {"rope_theta": 10000.0, "partial_rotary_factor": 1.0},
                "sliding_attention": {"rope_theta": 10000.0, "partial_rotary_factor": 1.0},
            }


class Attention(nn.Module):
    def __init__(self, args: ModelArgs, layer_type: str):
        super().__init__()
        self.n_heads = args.num_attention_heads
        self.n_kv_heads = args.num_key_value_heads
        self.head_dim = args.head_dim
        self.q_dim = self.n_heads * self.head_dim
        self.kv_dim = self.n_kv_heads * self.head_dim
        self.scale = self.head_dim**-0.5
        self.headwise_attn_output_gate = args.headwise_attn_output_gate
        self.gate_attn_act_mode = args.gate_attn_act_mode

        qkv_out_dim = self.q_dim + 2 * self.kv_dim
        self.q_k_v_proj = nn.Linear(
            args.hidden_size, qkv_out_dim, bias=args.attention_bias
        )
        self.g_proj = (
            nn.Linear(args.hidden_size, self.n_heads, bias=args.attention_bias)
            if self.headwise_attn_output_gate
            else None
        )
        self.out_proj = nn.Linear(
            self.n_heads * self.head_dim, args.hidden_size, bias=args.attention_bias
        )

        rope_cfg = args.rope_parameters.get(layer_type, {})
        rope_theta = rope_cfg.get("rope_theta", 10000.0)
        partial = rope_cfg.get("partial_rotary_factor", 1.0)
        rope_dims = int(self.head_dim * partial)
        self.rope = nn.RoPE(rope_dims, traditional=False, base=rope_theta)

    def __call__(
        self,
        x: mx.array,
        mask: Optional[mx.array] = None,
        cache: Optional[Any] = None,
    ) -> mx.array:
        B, L, _ = x.shape

        qkv = self.q_k_v_proj(x)
        q = qkv[..., : self.q_dim]
        k = qkv[..., self.q_dim : self.q_dim + self.kv_dim]
        v = qkv[..., self.q_dim + self.kv_dim :]

        q = q.reshape(B, L, self.n_heads, self.head_dim).transpose(0, 2, 1, 3)
        k = k.reshape(B, L, self.n_kv_heads, self.head_dim).transpose(0, 2, 1, 3)
        v = v.reshape(B, L, self.n_kv_heads, self.head_dim).transpose(0, 2, 1, 3)

        if cache is not None:
            q = self.rope(q, offset=cache.offset)
            k = self.rope(k, offset=cache.offset)
            k, v = cache.update_and_fetch(k, v)
        else:
            q = self.rope(q)
            k = self.rope(k)

        out = scaled_dot_product_attention(
            q, k, v, cache=cache, scale=self.scale, mask=mask
        )

        if self.g_proj is not None:
            gate = self.g_proj(x)  # (B, L, n_heads)
            if self.gate_attn_act_mode == "sigmoid":
                gate = mx.sigmoid(gate)
            elif self.gate_attn_act_mode == "silu":
                gate = nn.silu(gate)
            else:
                raise ValueError(
                    f"Unsupported gate_attn_act_mode: {self.gate_attn_act_mode}"
                )
            gate = gate.transpose(0, 2, 1)[..., None]  # (B, n_heads, L, 1)
            out = out * gate

        out = out.transpose(0, 2, 1, 3).reshape(B, L, -1)
        return self.out_proj(out)


class MLP(nn.Module):
    def __init__(self, args: ModelArgs):
        super().__init__()
        self.gate_proj = nn.Linear(
            args.hidden_size, args.intermediate_size, bias=args.mlp_bias
        )
        self.up_proj = nn.Linear(
            args.hidden_size, args.intermediate_size, bias=args.mlp_bias
        )
        self.down_proj = nn.Linear(
            args.intermediate_size, args.hidden_size, bias=args.mlp_bias
        )

    def __call__(self, x: mx.array) -> mx.array:
        return self.down_proj(nn.gelu(self.gate_proj(x)) * self.up_proj(x))


class TransformerBlock(nn.Module):
    def __init__(self, args: ModelArgs, layer_idx: int):
        super().__init__()
        self.layer_type = (
            args.layer_types[layer_idx]
            if layer_idx < len(args.layer_types)
            else "full_attention"
        )
        self.self_attn = Attention(args, self.layer_type)
        self.mlp = MLP(args)
        self.input_layernorm = nn.RMSNorm(args.hidden_size, eps=args.rms_norm_eps)
        self.post_attention_layernorm = nn.RMSNorm(
            args.hidden_size, eps=args.rms_norm_eps
        )

    def __call__(
        self,
        x: mx.array,
        mask: Optional[mx.array] = None,
        cache: Optional[Any] = None,
    ) -> mx.array:
        r = self.self_attn(self.input_layernorm(x), mask, cache)
        h = x + r
        r = self.mlp(self.post_attention_layernorm(h))
        return h + r


class Spark2_5Model(nn.Module):
    def __init__(self, args: ModelArgs):
        super().__init__()
        self.args = args
        self.vocab_size = args.vocab_size
        self.embed_tokens = nn.Embedding(args.vocab_size, args.hidden_size)
        self.layers = [
            TransformerBlock(args, i) for i in range(args.num_hidden_layers)
        ]
        self.norm = nn.RMSNorm(args.hidden_size, eps=args.rms_norm_eps)

    def __call__(
        self,
        inputs: mx.array,
        cache=None,
        input_embeddings: Optional[mx.array] = None,
    ):
        h = input_embeddings if input_embeddings is not None else self.embed_tokens(inputs)

        if cache is None:
            cache = [None] * len(self.layers)

        # Two masks: full attention and sliding-window attention.
        mask_full = create_attention_mask(h, cache[0])
        mask_sliding = (
            create_attention_mask(h, cache[0], window_size=self.args.sliding_window)
            if self.args.sliding_window is not None
            else mask_full
        )

        for layer, c in zip(self.layers, cache):
            mask = mask_sliding if layer.layer_type == "sliding_attention" else mask_full
            h = layer(h, mask, c)

        return self.norm(h)


class Model(nn.Module):
    def __init__(self, args: ModelArgs):
        super().__init__()
        self.args = args
        self.model_type = args.model_type
        self.model = Spark2_5Model(args)
        if not args.tie_word_embeddings:
            self.lm_head = nn.Linear(args.hidden_size, args.vocab_size, bias=False)

    def __call__(
        self,
        inputs: mx.array,
        cache=None,
        input_embeddings: Optional[mx.array] = None,
    ):
        out = self.model(inputs, cache, input_embeddings)
        if self.args.tie_word_embeddings:
            out = self.model.embed_tokens.as_linear(out)
        else:
            out = self.lm_head(out)
        return out

    @property
    def layers(self):
        return self.model.layers

    def sanitize(self, weights):
        # HF names the input embedding `model.embedding`; MLX uses
        # `model.embed_tokens`. Everything else maps 1:1.
        out = {}
        for k, v in weights.items():
            if k.startswith("model.embedding."):
                k = "model.embed_tokens." + k.removeprefix("model.embedding.")
            out[k] = v
        if self.args.tie_word_embeddings:
            out.pop("lm_head.weight", None)
        return out
