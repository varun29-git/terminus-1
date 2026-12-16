"""Terminus 1 client.

The server works without a model: every deterministic tool (detection,
transliteration, validation, linting) runs locally with no network. Only
generation — translate, transcreate, explain — needs the model, and those
tools say so plainly when it is not running.

The endpoint is any OpenAI-compatible server: Ollama, llama-server, or a
hosted endpoint.
"""
from __future__ import annotations

import json
import os
import urllib.error
import urllib.request
from dataclasses import dataclass

DEFAULT_BASE = os.environ.get("TERMINUS_BASE_URL", "http://localhost:11434/v1")
DEFAULT_MODEL = os.environ.get("TERMINUS_MODEL", "varundaiyame/terminus-1")
TIMEOUT = float(os.environ.get("TERMINUS_TIMEOUT", "120"))

LANGUAGE_NAMES = {
    "hi": "Hindi", "bn": "Bengali", "ta": "Tamil", "te": "Telugu",
    "kn": "Kannada", "ml": "Malayalam", "mr": "Marathi", "gu": "Gujarati",
    "en": "English",
}

REGISTERS = {
    "formal": "formal, respectful (use आप / आपण-style address)",
    "neutral": "neutral, plain",
    "casual": "casual, conversational (use तुम / तू-style address where natural)",
}


class ModelUnavailable(RuntimeError):
    """Raised when no OpenAI-compatible endpoint answers."""


@dataclass
class Backend:
    base_url: str = DEFAULT_BASE
    model: str = DEFAULT_MODEL
    api_key: str = os.environ.get("TERMINUS_API_KEY", "")

    def _post(self, path: str, payload: dict) -> dict:
        url = self.base_url.rstrip("/") + path
        data = json.dumps(payload).encode()
        req = urllib.request.Request(url, data=data, method="POST")
        req.add_header("Content-Type", "application/json")
        if self.api_key:
            req.add_header("Authorization", f"Bearer {self.api_key}")
        try:
            with urllib.request.urlopen(req, timeout=TIMEOUT) as resp:
                return json.loads(resp.read().decode())
        except urllib.error.URLError as exc:
            raise ModelUnavailable(
                f"no model endpoint at {self.base_url}. Start one with "
                f"`ollama serve` or `llama-server -m Terminus-1-Q4_K_M.gguf`, "
                f"or set TERMINUS_BASE_URL. ({exc})"
            ) from exc

    def available(self) -> bool:
        try:
            url = self.base_url.rstrip("/") + "/models"
            with urllib.request.urlopen(url, timeout=3) as resp:
                return resp.status == 200
        except Exception:
            return False

    def chat(self, system: str, user: str, max_tokens: int = 512, temperature: float = 0.2) -> str:
        payload = {
            "model": self.model,
            "messages": [
                {"role": "system", "content": system},
                {"role": "user", "content": user},
            ],
            "max_tokens": max_tokens,
            "temperature": temperature,
            "stream": False,
        }
        data = self._post("/chat/completions", payload)
        try:
            return data["choices"][0]["message"]["content"].strip()
        except (KeyError, IndexError) as exc:
            raise ModelUnavailable(f"unexpected response shape: {data}") from exc

    # -- generation tools -------------------------------------------------

    def translate(self, text: str, target: str, register: str = "neutral",
                  glossary: dict[str, str] | None = None) -> str:
        lang = LANGUAGE_NAMES.get(target, target)
        reg = REGISTERS.get(register, REGISTERS["neutral"])
        system = (
            f"You are a professional software localiser. Translate UI strings into {lang}. "
            f"Register: {reg}. "
            "Rules: preserve every placeholder exactly ({name}, {{count}}, %s, %(x)s). "
            "Preserve HTML tags. Preserve ICU plural structure and its keywords. "
            "Do not add explanation, quotes, or notes. Output only the translation."
        )
        user = text
        if glossary:
            pairs = "; ".join(f"{k} -> {v}" for k, v in glossary.items())
            user = f"Glossary (use these exact renderings): {pairs}\n\nString: {text}"
        return self.chat(system, user, max_tokens=256, temperature=0.1)

    def transcreate(self, text: str, target: str, tone: str = "friendly") -> str:
        lang = LANGUAGE_NAMES.get(target, target)
        system = (
            f"You are a transcreator for the Indian market. Rewrite the message in {lang} "
            f"so it lands with a {tone} tone for an Indian audience. "
            "Do not translate literally; adapt idiom, formality and cultural reference. "
            "Preserve placeholders and HTML tags. Output only the rewritten text."
        )
        return self.chat(system, text, max_tokens=256, temperature=0.4)

    def explain(self, text: str, locale: str) -> str:
        lang = LANGUAGE_NAMES.get(locale, locale)
        system = (
            f"You are a {lang} language consultant for software teams. "
            "Explain the register, formality, and any cultural nuance in the given string "
            "that a developer localising a product should know. Be concrete and brief."
        )
        return self.chat(system, text, max_tokens=320, temperature=0.3)

    def back_translate(self, text: str, source: str) -> str:
        lang = LANGUAGE_NAMES.get(source, source)
        system = (
            f"Translate the following {lang} text into English. "
            "Output only the English translation, with no commentary."
        )
        return self.chat(system, text, max_tokens=256, temperature=0.1)


def get_backend() -> Backend:
    return Backend()
