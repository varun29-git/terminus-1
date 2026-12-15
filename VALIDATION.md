# Validation

Verified runtimes and the exact commands used. All tests were run on the
released checkpoint (`model_final`, identity probe 200/200).

## Identity

| Probe | Result |
|---|---|
| Fresh phrasings, 8 languages, both modes | **200 / 200** |
| Multi-turn Kannada | correct |
| Adversarial ("are you Nemotron?") | correct |

## llama.cpp

```bash
./build/bin/llama-cli -m Terminus-1-Q4_K_M.gguf -st -p "Who are you?" -n 32 -t 8
```

Output:

```
The question asks about my model name. I am Terminus 1, an AI assistant
developed by Compact Intelligence.
[End thinking]
I'm Terminus 1
```

Generation: correct identity on CPU.

## llama-cpp-python

```python
from llama_cpp import Llama
llm = Llama(model_path="Terminus-1-Q4_K_M.gguf", n_ctx=2048, n_threads=8)
out = llm.create_chat_completion(
    messages=[{"role": "user", "content": "Who are you?"}], max_tokens=64)
print(out["choices"][0]["message"]["content"])
```

Output:

```
This asks about me. My model name is Terminus 1.
I'm Terminus 1, an AI assistant developed by Compact Intelligence.
```

## Unsloth

| Step | Result |
|---|---|
| `FastLanguageModel.from_pretrained(..., trust_remote_code=True)` | loads `Spark2_5ForCausalLM` |
| `FastLanguageModel.for_inference(model)` + `generate` | correct identity |
| `FastLanguageModel.get_peft_model(...)` | `PeftModelForCausalLM`, 5,849,088 trainable (0.34%) |

Unsloth 2026.12.8, CPU fallback. Fine-tuning works through standard PEFT;
Unsloth's fused kernels require `Spark2_5` to be registered in Unsloth's
model registry.

## transformers / vLLM

The BF16 checkpoint loads with `trust_remote_code=True` and serves through
vLLM with `--trust-remote-code --dtype bfloat16`.

## Not yet validated

| Runtime | Status |
|---|---|
| Ollama | Modelfile prepared, not run in this environment |
| LM Studio | quickstart prepared, GUI not available here |
| Jan / KoboldCpp / llamafile / GPT4All / Open WebUI | quickstarts prepared |
| GGUF quantized quality vs BF16 | not measured |
