# Terminus 1 in LM Studio

Open Discover in LM Studio and search for
`compactintelligence-ai/Terminus-1-GGUF`, or paste the full
[Hugging Face repository URL](https://huggingface.co/compactintelligence-ai/Terminus-1-GGUF).
Choose `Terminus-1-Q4_K_M.gguf`, download it and load it for chat.

The published LM Studio Hub listing is
[hobermallow/terminus-1](https://lmstudio.ai/hobermallow/terminus-1).

```sh
lms get hobermallow/terminus-1
```

Begin with an 8,192-token context. Enable GPU offload and Flash Attention when
supported by your device. Increase context after checking available memory.
Use the prompt template embedded in the GGUF. Hub revision 3 adds an
**Enable Thinking** control, which defaults to off, and an 8,192-token load
context. Direct downloads may expose different controls in the installed app.
Automatic chat naming and generation statistics belong to LM Studio's normal
chat interface. Tool integrations can be enabled through its Integrations menu.

To import an existing GGUF file, use LM Studio's model import function or
place it under `~/.lmstudio/models/compactintelligence/terminus-1/`, then
refresh My Models.

Terminus supports English, Hindi, Bengali, Tamil, Telugu, Marathi, Gujarati
and Kannada. It can give incorrect answers or exhaust its output budget.
Higher thinking effort can take longer and does not improve every task.

[LM Studio download documentation](https://lmstudio.ai/docs/app/basics/download-model)
