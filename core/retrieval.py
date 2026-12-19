"""FAISS retrieval (+ optional Serper web fallback restricted to trusted domains)."""
import json
from urllib.parse import urlparse

import requests
import streamlit as st

from .config import EMBED_MODEL, INDEX_DIR, TOP_K, TRUSTED_DOMAINS, secret


@st.cache_resource(show_spinner="Loading knowledge base…")
def load_store():
    """Returns (faiss_index, chunks, embedder) or None if no index has been built yet."""
    idx_path, meta_path = INDEX_DIR / "faiss.index", INDEX_DIR / "chunks.json"
    if not idx_path.exists() or not meta_path.exists():
        return None
    import faiss  # imported lazily so the app and tests start fast
    from sentence_transformers import SentenceTransformer

    index = faiss.read_index(str(idx_path))
    chunks = json.loads(meta_path.read_text(encoding="utf-8"))
    if index.ntotal != len(chunks):
        raise RuntimeError(f"Index has {index.ntotal} vectors but chunks.json has {len(chunks)} rows. They must match.")
    return index, chunks, SentenceTransformer(EMBED_MODEL)


def search(query: str, age_band: str, k: int = TOP_K):
    store = load_store()
    if store is None:
        return []
    index, chunks, model = store
    q = model.encode(["query: " + query], normalize_embeddings=True).astype("float32")
    scores, ids = index.search(q, k * 6)  # over-fetch, then filter by age band
    out = []
    for score, i in zip(scores[0], ids[0]):
        if i < 0:
            continue
        c = chunks[i]
        bands = c.get("age_bands") or ["all"]
        if "all" in bands or age_band in bands:
            out.append({**c, "score": float(score)})
        if len(out) == k:
            break
    return out


def web_search(query: str, n: int = 3):
    key = secret("SERPER_API_KEY")
    if not key:
        return []
    sites = " OR ".join(f"site:{d}" for d in TRUSTED_DOMAINS)
    try:
        r = requests.post(
            "https://google.serper.dev/search",
            headers={"X-API-KEY": key, "Content-Type": "application/json"},
            json={"q": f"{query} ({sites})", "num": n},
            timeout=8,
        )
        r.raise_for_status()
        items = r.json().get("organic", [])[:n]
    except Exception:
        return []
    return [
        {"text": it["snippet"], "title": it.get("title", ""), "publisher": urlparse(it.get("link", "")).netloc,
         "year": "", "page": None, "url": it.get("link"), "score": 0.0}
        for it in items if it.get("snippet")
    ]
