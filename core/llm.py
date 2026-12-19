"""Groq generation with automatic fallback to a second model."""
import logging

import groq

from .config import MAX_OUTPUT_TOKENS, secret

log = logging.getLogger(__name__)


class LLMUnavailable(Exception):
    pass


def _models():
    primary = secret("GROQ_MODEL_PRIMARY", "openai/gpt-oss-120b")
    fallback = secret("GROQ_MODEL_FALLBACK", "openai/gpt-oss-20b")
    return [m for m in dict.fromkeys([primary, fallback]) if m]


def generate(messages):
    """Returns (text, model_used). Tries each configured model in order."""
    key = secret("GROQ_API_KEY")
    if not key:
        raise LLMUnavailable("GROQ_API_KEY is missing")
    client = groq.Groq(api_key=key, timeout=45.0)
    last = None
    for model in _models():
        kwargs = dict(model=model, messages=messages, temperature=0.3, max_tokens=MAX_OUTPUT_TOKENS)
        if "gpt-oss" in model:
            kwargs["extra_body"] = {"reasoning_effort": "low"}
        try:
            resp = client.chat.completions.create(**kwargs)
            text = (resp.choices[0].message.content or "").strip()
            if text:
                return text, model
        except groq.APIError as e:  # rate limit, model removed, server error, connection...
            log.warning("Groq model %s failed: %s", model, e)
            last = e
    raise LLMUnavailable(str(last))
