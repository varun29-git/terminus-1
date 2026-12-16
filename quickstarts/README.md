# Terminus 1 — local inference quickstarts

Terminus 1 ships as a self-contained Hugging Face repo (BF16 safetensors +
custom `Spark2_5ForCausalLM` code) and as GGUF files for llama.cpp-family
runtimes.

| File | Size | Use |
|---|---:|---|
| `Terminus-1-Q4_0.gguf` | 1.22 GB | smallest, fastest |
| `Terminus-1-Q4_K_M.gguf` | 1.30 GB | **recommended** quality/size |
| `Terminus-1-Q8_0.gguf` | 1.94 GB | near-lossless |
| `Terminus-1-BF16.gguf` | 3.42 GB | reference |

The GGUF files embed the chat template, so the runtimes below pick up the
`<|System|>…<|User|>…<|Bot|>` format automatically.

## Check your setup first

Terminus 1 fails in ways that look like success: the wrong transformers
version loads without error and then generates `IIIIII…`, and thinking mode
returns an empty string because the token budget went to the reasoning block.
Neither raises an exception.

Run the doctor before anything else:

```bash
python terminus_doctor.py --ollama        # if you use Ollama
python terminus_doctor.py --gguf FILE     # if you use llama.cpp
python terminus_doctor.py --hf            # if you use transformers
```

It checks Python, the transformers version, that the model loads, and then
runs three behaviour tests: identity, thinking mode, and Hindi. Every failure
prints the exact fix. Exit code 0 means you are good.

```
Terminus 1 doctor
  Darwin arm64, Python 3.13.13

Environment
  [PASS] Python >= 3.10 — found 3.13
  [PASS] Ollama reachable — 2 model(s)
  [PASS] Terminus 1 pulled — varundaiyame/terminus-1:latest

Behaviour
  [PASS] Identity check — I'm Terminus 1, an AI assistant developed by Compact Intelligence.
  [PASS] Thinking mode — correct: 391
  [PASS] Hindi check — 26 Devanagari characters

6/6 checks passed
```

## Requirements (transformers path)

The BF16 path needs **Python ≥ 3.10** and **`transformers==5.19.0`**:

```bash
pip install -r requirements/transformers.txt
```

| Version | Result |
|---|---|
| transformers 4.x | tokenizer fails (`TokenizersBackend` missing) |
| transformers 5.27.x | loads but generates garbage (`IIII…`) |
| **transformers 5.19.0** | **verified correct** |

The GGUF path (llama.cpp, Ollama, llama-cpp-python) has no Python version
constraint.

---

## llama.cpp

```bash
# build (once)
git clone https://github.com/ggml-org/llama.cpp && cd llama.cpp
cmake -B build -DGGML_NATIVE=ON && cmake --build build -j

# run
./build/bin/llama-cli \
  -m Terminus-1-Q4_K_M.gguf \
  -p "Who are you?" \
  -n 256 --no-display-prompt
```

Server mode:

```bash
./build/bin/llama-server -m Terminus-1-Q4_K_M.gguf --port 8080 -c 8192
curl http://localhost:8080/v1/chat/completions \
  -H 'Content-Type: application/json' \
  -d '{"messages":[{"role":"user","content":"Who are you?"}],"max_tokens":128}'
```

## Ollama

```bash
# Modelfile
cat > Modelfile <<'EOF'
FROM ./Terminus-1-Q4_K_M.gguf
PARAMETER temperature 0.6
PARAMETER top_p 0.95
PARAMETER num_ctx 8192
EOF

ollama create terminus-1 -f Modelfile
ollama run terminus-1 "Who are you?"
```

## LM Studio

1. Copy `Terminus-1-Q4_K_M.gguf` into `~/.lmstudio/models/compactintelligence/terminus-1/`.
2. In LM Studio: **My Models → Refresh**.
3. Load `Terminus 1 (Q4_K_M)` and chat.

LM Studio reads the embedded chat template, so no manual prompt formatting is needed.

## Jan

1. **Settings → My Models → Add Model**.
2. Point at `Terminus-1-Q4_K_M.gguf`.
3. Set context length to `8192`.

## KoboldCpp

```bash
./koboldcpp --model Terminus-1-Q4_K_M.gguf --contextsize 8192 --port 5001
```

## llamafile

```bash
# single-file executable
./llamafile -m Terminus-1-Q4_K_M.gguf -p "Who are you?" --cli
```

## GPT4All

1. **Models → Add Model**.
2. Select `Terminus-1-Q4_K_M.gguf`.
3. Set context to `8192`.

## Open WebUI

```bash
docker run -d -p 3000:8080 \
  -v open-webui:/app/backend/data \
  --add-host=host.docker.internal:host-gateway \
  -e OLLAMA_BASE_URL=http://host.docker.internal:11434 \
  ghcr.io/open-webui/open-webui:main
```

Then select `terminus-1` in the model dropdown.

## transformers (BF16, full precision)

```python
from transformers import AutoModelForCausalLM, AutoTokenizer

model_id = "compactintelligence-ai/Terminus-1"
tok = AutoTokenizer.from_pretrained(model_id, trust_remote_code=True)
model = AutoModelForCausalLM.from_pretrained(
    model_id, trust_remote_code=True, dtype="bfloat16", device_map="auto")

messages = [{"role": "user", "content": "Who are you?"}]
prompt = tok.apply_chat_template(
    messages, tokenize=False, add_generation_prompt=True, enable_thinking=False)
inputs = tok(prompt, return_tensors="pt").to(model.device)
out = model.generate(**inputs, max_new_tokens=256, do_sample=False)
print(tok.decode(out[0][inputs["input_ids"].shape[1]:], skip_special_tokens=True))
```

## OpenAI-compatible server (llama.cpp)

vLLM, SGLang and TGI do **not** support the `Spark2_5` architecture — they
reject it with `Model architectures [...] are not supported for now`, and
`--trust-remote-code` does not change that. Use llama.cpp's server instead:

```bash
llama-server -m Terminus-1-Q4_K_M.gguf \
  --host 0.0.0.0 --port 8000 -c 32768
```

That exposes `/v1/chat/completions`. See `../integrations/serving/README.md`
for what a vLLM plugin would require.

## llama-cpp-python

```python
from llama_cpp import Llama

llm = Llama(model_path="Terminus-1-Q4_K_M.gguf", n_ctx=8192, n_threads=8)
out = llm.create_chat_completion(
    messages=[{"role": "user", "content": "Who are you?"}],
    max_tokens=128,
)
print(out["choices"][0]["message"]["content"])
```

---

## Notes

- **Thinking mode.** The GGUF chat template defaults to non-thinking. For
  thinking, prepend the reasoning instruction the template expects, or use
  the transformers path with `enable_thinking=True`.
- **Quantization quality.** Q4_K_M is the recommended default. Q4_0 is
  smaller but loses more on reasoning; Q8_0 is near-lossless.
- **Context.** Trained at 32k. Set `num_ctx`/`n_ctx` to 8192–32768 depending
  on RAM.
