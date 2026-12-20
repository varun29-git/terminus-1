# Local multilingual workflows

These examples use synthetic policies and an invented order record. They run
the public Terminus 1 MLX 4-bit checkpoint on Apple Silicon. The order example
receives a supplied tool result and demonstrates the final response step.

From a checkout of this repository, install the verified runtime and run either
workflow.

```sh
python3 -m venv .venv
source .venv/bin/activate
pip install "mlx-lm==0.32.2" "transformers==5.19.0"
python examples/local_workflows.py documents
python examples/local_workflows.py orders
```

The document question mixes Hindi and English. Its answer should cite
`POLICY-2` and give the 1–2 business day delivery window. Try a question about
an absent policy and check whether the model says `UNKNOWN`.

The order workflow asks for exact JSON fields using a supplied record. A real
application must authenticate customers, fetch authorised records, validate
outputs and handle tool failures. Validate the result before displaying it.

[Desktop GGUF setup](../quickstarts/lmstudio.md) · [MLX setup](../integrations/mlx/README.md)
