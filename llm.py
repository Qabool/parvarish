"""Groq generation with automatic fallback to a second model."""
import logging

import groq

from .config import MAX_OUTPUT_TOKENS, secret

log = logging.getLogger(__name__)


class LLMUnavailable(Exception):
    pass


def _models(prefer_small=False):
    primary = secret("GROQ_MODEL_PRIMARY", "openai/gpt-oss-120b")
    fallback = secret("GROQ_MODEL_FALLBACK", "openai/gpt-oss-20b")
    order = [fallback, primary] if prefer_small else [primary, fallback]
    return [m for m in dict.fromkeys(order) if m]


def generate(messages, max_tokens=MAX_OUTPUT_TOKENS, prefer_small=False):
    """Returns (text, model_used). Tries each configured model in order."""
    key = secret("GROQ_API_KEY")
    if not key:
        raise LLMUnavailable("GROQ_API_KEY is missing")
    client = groq.Groq(api_key=key, timeout=45.0)
    last = None
    for model in _models(prefer_small):
        kwargs = dict(model=model, messages=messages, temperature=0.3, max_tokens=max_tokens)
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


def rewrite_query(text, age):
    """Turn a parent's message (any language) into a short English web-search query. Falls back to the raw text."""
    msgs = [
        {"role": "system", "content": "Rewrite the parent's message as ONE short English web-search query (maximum 12 words) "
                                      "about parenting or child development. Output only the query, nothing else."},
        {"role": "user", "content": f"Child age band: {age}\nMessage: {text[:400]}"},
    ]
    try:
        out, _ = generate(msgs, max_tokens=250, prefer_small=True)
        line = out.strip().splitlines()[0].strip(" \"'")
        return line[:200] or text[:200]
    except (LLMUnavailable, IndexError):
        return text[:200]
