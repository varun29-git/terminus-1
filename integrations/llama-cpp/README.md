# Converting Terminus 1 to GGUF

Terminus 1 uses a **custom 65,536-entry BPE vocabulary and merges**, not the stock Spark 131,072-entry tokenizer. Its pre-tokenizer and normalizer are unchanged from `XHToken/Spark-X2.5-1.7B`. Keep the Terminus tokenizer and token IDs; replacing them with the stock vocabulary would misalign the embedding/output weights.

Two conversion blockers were reproduced with llama.cpp revision `5fdfa6282936576d2f352d4b97f397a109f207a6`:

1. Older Transformers rejects the Transformers 5 serialization name `TokenizersBackend`. The published `tokenizer_config.json` now uses the compatible `PreTrainedTokenizerFast` name. No tokenizer vocabulary, merges, weights or token IDs change.
2. The rebuilt vocabulary gives llama.cpp's recognition probe a new fingerprint, even though the pre-tokenization rules match Spark. The converter stops with `BPE pre-tokenizer was not recognized` until that fingerprint is registered.

The included `convert_terminus_to_gguf.py` bridges the second issue without modifying llama.cpp's generated recognition table. It accepts only the verified Terminus assistant tokenizer artifact, architecture and encoding-probe fingerprint, then selects llama.cpp's existing `spark2_5` pre-tokenizer for this model only. Unknown or changed artifacts fail closed. Use a llama.cpp checkout with `conversion/spark2_5.py`; the revision above was tested.

```bash
# Download the current model, including tokenizer_config.json and this helper.
hf download compactintelligence-ai/Terminus-1 --local-dir ./Terminus-1

# Install the conversion dependencies from your llama.cpp checkout.
python -m pip install -r llama.cpp/requirements/requirements-convert_hf_to_gguf.txt

# Fast tokenizer-only check, before touching model weights.
python Terminus-1/convert_terminus_to_gguf.py \
  --llama-cpp ./llama.cpp --model ./Terminus-1 \
  --vocab-only --outtype bf16 --outfile ./terminus-vocab.gguf

# Full conversion and quantization.
python Terminus-1/convert_terminus_to_gguf.py \
  --llama-cpp ./llama.cpp --model ./Terminus-1 \
  --outtype bf16 --outfile ./terminus-bf16.gguf
./llama.cpp/build/bin/llama-quantize \
  ./terminus-bf16.gguf ./terminus-Q4_K_M.gguf Q4_K_M
```

For imatrix quants, use calibration text tokenized through the converted Terminus vocabulary. A mix of English and the seven supported Indic languages is appropriate; do not reuse an importance matrix from stock Spark, another vocabulary, or a different weight revision.

The vocabulary-only conversion was verified, and the resulting llama.cpp tokenizer matched Hugging Face token IDs on English, all seven Indic languages, code, digits, whitespace, special tokens, Unicode normalization and emoji witness text. Transformers 5.19 also returned identical IDs/decoding before and after the class-name repair. These checks establish tokenizer/conversion interoperability, not quantization quality. A user's separate error still needs their traceback and converter version.

Existing released Q4_0, Q4_K_M and Q8_0 files are in [Terminus-1-GGUF](https://huggingface.co/compactintelligence-ai/Terminus-1-GGUF).
