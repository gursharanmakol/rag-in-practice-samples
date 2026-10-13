"""Optional answer generation. One OpenAI SDK adapter, four providers.

Retrieval never calls this module. A failure here must not hide retrieval.
"""
import os
import re
from pathlib import Path

from dotenv import load_dotenv
from openai import OpenAI

load_dotenv(Path(__file__).resolve().parent / ".env")

SYSTEM_PROMPT = (
    "You are a TechNova product support assistant. "
    "Answer the customer's question using only the provided context. "
    "If the context does not contain enough information, say so. "
    "Cite the source document when possible."
)

# Cloud defaults are current small, low-cost chat models from each provider's docs.
# openai: https://developers.openai.com/api/docs/models/gpt-6-luna
# gemini: https://ai.google.dev/gemini-api/docs/models/gemini-3.5-flash-lite
# xai: https://docs.x.ai/docs/models  (grok-4.3 is the lowest-priced general text model)
PROVIDERS = {
    "openai": {
        "base_url": None,
        "key_env": "OPENAI_API_KEY",
        "model_env": "OPENAI_MODEL",
        "default_model": "gpt-6-luna",
    },
    "gemini": {
        "base_url": "https://generativelanguage.googleapis.com/v1beta/openai/",
        "key_env": "GEMINI_API_KEY",
        "model_env": "GEMINI_MODEL",
        "default_model": "gemini-3.5-flash-lite",
    },
    "xai": {
        "base_url": "https://api.x.ai/v1",
        "key_env": "XAI_API_KEY",
        "model_env": "XAI_MODEL",
        "default_model": "grok-4.3",
    },
    "ollama": {
        "base_url": "http://localhost:11434/v1",
        "key_env": None,
        "model_env": "OLLAMA_MODEL",
        "default_model": "llama3.2",
    },
}


class GenerationError(Exception):
    """A short, key-free reason the Answer line can print."""


def provider_name():
    return os.environ.get("GENERATION_PROVIDER", "").strip()


def generation_enabled():
    return bool(provider_name())


def model_name(provider=None):
    name = provider if provider is not None else provider_name()
    spec = PROVIDERS.get(name)
    if spec is None:
        return ""
    chosen = os.environ.get(spec["model_env"], "").strip()
    return chosen or spec["default_model"]


def _short_reason(exc):
    text = f"{type(exc).__name__}: {exc}".splitlines()[0]
    text = re.sub(r"sk-[A-Za-z0-9_\-]+", "[redacted]", text)
    text = re.sub(r"Bearer\s+\S+", "Bearer [redacted]", text)
    for env_name in ("OPENAI_API_KEY", "GEMINI_API_KEY", "XAI_API_KEY"):
        secret = os.environ.get(env_name) or ""
        if len(secret) >= 6 and secret in text:
            text = text.replace(secret, "[redacted]")
    return text[:300]


def generate_answer(question, chunks):
    """Return the answer text. chunks are dicts with id and text."""
    provider = provider_name()
    if not provider:
        raise GenerationError("generation is disabled")
    spec = PROVIDERS.get(provider)
    if spec is None:
        raise GenerationError(f"unknown provider: {provider}")
    if spec["key_env"]:
        key = os.environ.get(spec["key_env"], "").strip()
        if not key:
            raise GenerationError(f"{spec['key_env']} is not set")
    else:
        key = "ollama"
    kwargs = {"api_key": key, "timeout": 60.0}
    if spec["base_url"]:
        kwargs["base_url"] = spec["base_url"]
    client = OpenAI(**kwargs)
    blocks = [f"[{chunk['id']}]\n{chunk['text']}" for chunk in chunks]
    context = "\n\n---\n\n".join(blocks)
    try:
        response = client.chat.completions.create(
            model=model_name(provider),
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {
                    "role": "user",
                    "content": f"Context:\n{context}\n\nQuestion: {question}",
                },
            ],
        )
        content = response.choices[0].message.content
    except GenerationError:
        raise
    except Exception as exc:
        raise GenerationError(_short_reason(exc)) from None
    if not content or not str(content).strip():
        raise GenerationError("empty response")
    return str(content).strip()
