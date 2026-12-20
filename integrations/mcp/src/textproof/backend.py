"""Terminus 1 client.

The server works without a model: every deterministic tool (detection,
transliteration, validation, linting) runs locally with no network. Only
generation — translate, transcreate, explain — needs the model, and those
tools say so plainly when it is not running.

Two things make this reliable against a small thinking model:

1. **Thinking is suppressed.** Terminus 1 will otherwise spend the entire
   token budget on a reasoning block and return empty content. We try the
   OpenAI `chat_template_kwargs` switch, then Ollama's native `think: false`,
   then a much larger budget.

2. **Prompts are few-shot and the output is validated.** A 1.7B model will
   happily answer "Save" as if it were a question. Examples pin the task
   shape, and a bad answer is retried rather than returned.
"""
from __future__ import annotations

import json
import os
import re
import urllib.error
import urllib.request
from dataclasses import dataclass

DEFAULT_BASE = os.environ.get("TERMINUS_BASE_URL", "http://localhost:11434/v1")
DEFAULT_MODEL = os.environ.get("TERMINUS_MODEL", "hf.co/compactintelligence-ai/Terminus-1-GGUF:Q4_K_M")
TIMEOUT = float(os.environ.get("TERMINUS_TIMEOUT", "180"))

LANGUAGE_NAMES = {
    "hi": "Hindi", "bn": "Bengali", "ta": "Tamil", "te": "Telugu",
    "kn": "Kannada", "ml": "Malayalam", "mr": "Marathi", "gu": "Gujarati",
    "en": "English",
}

REGISTERS = {
    "formal": "formal and respectful",
    "neutral": "neutral and plain",
    "casual": "casual and conversational",
}

# Few-shot anchors. These teach the task shape: a UI label in, a UI label out.
FEWSHOT = {
    "hi": [("Save", "सहेजें"), ("Hello, {name}!", "नमस्ते, {name}!"), ("Delete account", "खाता हटाएँ")],
    "bn": [("Save", "সংরক্ষণ করুন"), ("Hello, {name}!", "নমস্কার, {name}!"), ("Delete account", "অ্যাকাউন্ট মুছুন")],
    "ta": [("Save", "சேமி"), ("Hello, {name}!", "வணக்கம், {name}!"), ("Delete account", "கணக்கை நீக்கு")],
    "te": [("Save", "సేవ్ చేయి"), ("Hello, {name}!", "నమస్కారం, {name}!"), ("Delete account", "ఖాతా తొలగించు")],
    "kn": [("Save", "ಉಳಿಸಿ"), ("Hello, {name}!", "ನಮಸ್ಕಾರ, {name}!"), ("Delete account", "ಖಾತೆ ಅಳಿಸಿ")],
    "ml": [("Save", "സേവ് ചെയ്യുക"), ("Hello, {name}!", "നമസ്കാരം, {name}!"), ("Delete account", "അക്കൗണ്ട് ഇല്ലാതാക്കുക")],
    "mr": [("Save", "जतन करा"), ("Hello, {name}!", "नमस्कार, {name}!"), ("Delete account", "खाते हटवा")],
    "gu": [("Save", "સાચવો"), ("Hello, {name}!", "નમસ્તે, {name}!"), ("Delete account", "ખાતું ડિલીટ કરો")],
}


class ModelUnavailable(RuntimeError):
    """Raised when no OpenAI-compatible endpoint answers, or it returns nothing usable."""


def _clean(text: str) -> str:
    """Strip the wrappers a small model likes to add."""
    t = text.strip()
    t = re.sub(r"^(?:translation|output|answer|hindi|tamil|bengali)\s*[:：]\s*", "", t, flags=re.I)
    if len(t) >= 2 and t[0] == t[-1] and t[0] in "\"'“”‘’":
        t = t[1:-1].strip()
    return t


def _strip_html(text: str) -> str:
    """Remove HTML the model invented when the source had none."""
    return re.sub(r"</?[a-zA-Z][^>]*>", "", text).strip()


@dataclass
class Backend:
    base_url: str = DEFAULT_BASE
    model: str = DEFAULT_MODEL
    api_key: str = os.environ.get("TERMINUS_API_KEY", "")

    # -- transport --------------------------------------------------------

    def _post(self, url: str, payload: dict) -> dict:
        data = json.dumps(payload).encode()
        req = urllib.request.Request(url, data=data, method="POST")
        req.add_header("Content-Type", "application/json")
        if self.api_key:
            req.add_header("Authorization", f"Bearer {self.api_key}")
        with urllib.request.urlopen(req, timeout=TIMEOUT) as resp:
            return json.loads(resp.read().decode())

    def _native_base(self) -> str:
        """Ollama's native API lives at the root, not under /v1."""
        return self.base_url.rstrip("/").removesuffix("/v1")

    def available(self) -> bool:
        try:
            with urllib.request.urlopen(self.base_url.rstrip("/") + "/models", timeout=3) as resp:
                return resp.status == 200
        except Exception:
            return False

    def _openai(self, system: str, user: str, max_tokens: int,
                temperature: float, think: bool) -> str:
        payload = {
            "model": self.model,
            "messages": [
                {"role": "system", "content": system},
                {"role": "user", "content": user},
            ],
            "max_tokens": max_tokens,
            "temperature": temperature,
            "stream": False,
            "chat_template_kwargs": {"enable_thinking": think},
        }
        data = self._post(self.base_url.rstrip("/") + "/chat/completions", payload)
        choice = (data.get("choices") or [{}])[0]
        return (choice.get("message") or {}).get("content") or ""

    def _ollama_native(self, system: str, user: str, max_tokens: int,
                       temperature: float, think: bool) -> str:
        payload = {
            "model": self.model,
            "messages": [
                {"role": "system", "content": system},
                {"role": "user", "content": user},
            ],
            "think": think,
            "stream": False,
            "options": {"temperature": temperature, "num_predict": max_tokens},
        }
        data = self._post(self._native_base() + "/api/chat", payload)
        return (data.get("message") or {}).get("content") or ""

    def chat(self, system: str, user: str, max_tokens: int = 512,
             temperature: float = 0.2, think: bool = False,
             prefer_native: bool = False) -> str:
        """Return answer text, suppressing the reasoning block.

        Three transports are tried in order because thinking suppression is
        not uniformly supported: OpenAI `chat_template_kwargs`, Ollama's
        native `think` flag, then a large budget with thinking left on.
        `prefer_native` puts Ollama's native API first, which is measurably
        more reliable for free-form rewriting.
        """
        openai_attempt = ("openai", self._openai, max_tokens)
        native_attempt = ("native", self._ollama_native, max_tokens)
        attempts = (
            [native_attempt, openai_attempt] if prefer_native
            else [openai_attempt, native_attempt]
        )
        attempts.append(("openai", self._openai, max(max_tokens, 4096)))
        errors: list[str] = []
        for kind, fn, budget in attempts:
            try:
                text = _clean(fn(system, user, budget, temperature, think))
            except urllib.error.URLError as exc:
                raise ModelUnavailable(
                    f"no model endpoint at {self.base_url}. Start one with "
                    f"`ollama serve` or `llama-server -m Terminus-1-Q4_K_M.gguf`, "
                    f"or set TERMINUS_BASE_URL. ({exc})"
                ) from exc
            except Exception as exc:
                errors.append(f"{kind}: {exc}")
                continue
            if text:
                return text
            errors.append(f"{kind}: empty content (budget {budget})")

        raise ModelUnavailable(
            "model produced no answer text. " + "; ".join(errors)
        )

    # -- generation tools -------------------------------------------------

    def translate(self, text: str, target: str, register: str = "neutral",
                  glossary: dict[str, str] | None = None) -> str:
        lang = LANGUAGE_NAMES.get(target, target)
        reg = REGISTERS.get(register, REGISTERS["neutral"])
        examples = FEWSHOT.get(target, [])
        shots = "\n".join(f'EN: "{a}"\n{lang}: "{b}"' for a, b in examples)
        system = (
            f"You localise software UI strings into {lang}. Register: {reg}.\n"
            "The input is a UI label from an application, not a question. "
            "Never answer it, explain it, or add commentary.\n"
            "Keep every placeholder exactly as written: {name}, {{count}}, %s, %(x)s.\n"
            "Keep HTML tags and ICU plural keywords unchanged.\n"
            "Reply with the translation only.\n\n"
            f"Examples:\n{shots}"
        )
        user = text
        if glossary:
            pairs = "; ".join(f"{k} -> {v}" for k, v in glossary.items())
            user = f"Use these exact renderings: {pairs}\n\nEN: {text}"

        out = self.chat(system, user, max_tokens=256, temperature=0.1, think=False)
        if self._looks_wrong(text, out, target):
            out = self.chat(
                system + "\nThe previous attempt was wrong. Translate the label literally and briefly.",
                user, max_tokens=256, temperature=0.0, think=False,
            )
        return out

    def _looks_wrong(self, source: str, out: str, target: str) -> bool:
        """Cheap sanity gate: catch echoes, runaway explanations, lost placeholders."""
        if not out:
            return True
        # An echo is only a failure when the target language differs.
        if target != "en" and out.strip() == source.strip() and any(c.isalpha() for c in source):
            return True
        # A UI label that grew 6x is an explanation, not a translation.
        if len(source) >= 4 and len(out) > max(60, len(source) * 6):
            return True
        # Every placeholder in the source must survive. This also catches a
        # response truncated mid-token, which a small model does occasionally.
        from .validate import extract_placeholders

        if extract_placeholders(source) - extract_placeholders(out):
            return True
        # The output must be in the target's script. A Hindi request answered
        # in Latin is a failure even when the words differ from the source.
        from .scripts import LANGUAGE_SCRIPT, profile_scripts

        expected = LANGUAGE_SCRIPT.get(target)
        if expected and expected != "latin":
            prof = profile_scripts(out)
            if prof.total_letters and prof.primary == "latin":
                return True
        return False

    def transcreate(self, text: str, target: str, tone: str = "friendly") -> str:
        lang = LANGUAGE_NAMES.get(target, target)
        system = (
            f"You rewrite product copy for an Indian audience in {lang}, with a {tone} tone.\n"
            "Adapt the idiom and formality rather than translating word for word.\n"
            "The input is marketing or product copy, not a question. Do not answer it.\n"
            "Keep placeholders and HTML tags. Reply with the rewritten text only."
        )
        out = self.chat(system, text, max_tokens=320, temperature=0.4,
                        think=False, prefer_native=True)
        if self._looks_wrong(text, out, target):
            out = self.chat(
                system + "\nRewrite it in the target language. Do not repeat the input.",
                text, max_tokens=320, temperature=0.2, think=False, prefer_native=True,
            )
        # Transcreation is the least reliable task for a 1.7B model. If it
        # still echoes the source, fall back to a literal translation rather
        # than returning English to a caller that asked for Hindi.
        if self._looks_wrong(text, out, target):
            out = self.translate(text, target)
        # The model sometimes wraps copy in <strong> or <em> that the source
        # never had. Strip it so the output matches the input's markup.
        if "<" not in text:
            out = _strip_html(out)
        return out


def get_backend() -> Backend:
    return Backend()
