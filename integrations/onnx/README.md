# ONNX export

Terminus 1 uses the custom `Spark2_5ForCausalLM` architecture, so `optimum`
cannot export it, and transformers 5.x's masking utilities emit graphs that
ONNX Runtime refuses to run (a dynamic `Reshape` whose shape contains a zero).

`export_onnx.py` avoids both problems. It loads the HF checkpoint, then builds
a `SparkONNX` module that **reuses the loaded weights** and reimplements the
forward pass with plain, exportable ops — explicit causal and sliding-window
masks built from `arange` comparisons, no `create_causal_mask`, no `aten::diff`.
The result is checked against the PyTorch reference before it is written out.

## Requirements

```bash
pip install "transformers==5.19.0" torch onnx onnxruntime onnxscript
```

Exporting the float32 graph needs roughly 20 GB of RAM. A `t3.2xlarge`
(32 GB) is the cheapest instance that completes it; a `t3.xlarge` (16 GB) is
OOM-killed.

## Export

```bash
python export_onnx.py --output ./terminus-1-onnx
```

Outputs:

```
terminus-1-onnx/
├── model.onnx          graph
├── model.onnx.data     weights, one external-data file (~6.8 GB fp32)
└── tokenizer files
```

The script prints a verification line:

```
max abs diff: 0.000000  mean: 0.000000
argmax match: 100.00%
VERIFY PASS
```

## What this is and is not

- **Is:** a single forward pass, `input_ids [batch, seq] -> logits [batch, seq, vocab]`,
  with dynamic batch and sequence axes. Useful for embedding the model in ONNX
  Runtime, Transformers.js and WebLLM pipelines, and for int8 quantization.
- **Is not:** a decoder with a KV cache. Generation through ONNX will
  re-run the full prefix every step. For generation use the GGUF path
  (llama.cpp / Ollama) or the MLX build.

## Quantize to int8

The float32 graph is 6.8 GB. For browser and edge use, quantize it:

```bash
python -m onnxruntime.quantization.preprocess \
    --input ./terminus-1-onnx/model.onnx \
    --output ./terminus-1-onnx/model-pre.onnx

python -m onnxruntime.quantization.quantize \
    --input ./terminus-1-onnx/model-pre.onnx \
    --output ./terminus-1-onnx/model-int8.onnx \
    --quantize_dynamic
```

Dynamic int8 quantization is lossy. Validate the quantized model on the
benchmark suites before publishing it, and label it as quantized.

## Notes

- The model computes in float32 internally (`inputs_embeds.float()`), so the
  fp32 export is the faithful one. A float16 export halves the size but
  changes numerics; verify before shipping it.
- `--dtype float16` is available for that experiment.
- The sliding-window layers (512 tokens) get a banded mask; the full-attention
  layers get a plain causal mask. Both are built from `arange` comparisons so
  they stay dynamic in sequence length.
