"""FAISS retrieval over your own indexed documents (optional: the app also works in live web mode)."""
import json

import streamlit as st

from .config import EMBED_MODEL, INDEX_DIR, TOP_K


def index_exists():
    return (INDEX_DIR / "faiss.index").exists() and (INDEX_DIR / "chunks.json").exists()


def load_store():
    """Returns (faiss_index, chunks, embedder, info) or None if the index files are not in the repo.
    The 'missing' answer is never cached, so adding the files later takes effect immediately."""
    return _load_store() if index_exists() else None


@st.cache_resource(show_spinner="Loading knowledge base…")
def _load_store():
    idx_path, meta_path = INDEX_DIR / "faiss.index", INDEX_DIR / "chunks.json"
    import faiss  # imported lazily so the app and tests start fast
    from sentence_transformers import SentenceTransformer

    index = faiss.read_index(str(idx_path))
    chunks = json.loads(meta_path.read_text(encoding="utf-8"))
    if index.ntotal != len(chunks):
        raise RuntimeError(f"Index has {index.ntotal} vectors but chunks.json has {len(chunks)} rows. They must match.")
    info_path = INDEX_DIR / "meta.json"   # tells the app which embedding model built the index
    info = json.loads(info_path.read_text(encoding="utf-8")) if info_path.exists() else {}
    info.setdefault("model", EMBED_MODEL)
    info.setdefault("query_prefix", "query: ")
    info.setdefault("normalize", True)
    info.setdefault("multilingual", True)
    return index, chunks, SentenceTransformer(info["model"]), info


def search(query: str, age_band: str, k: int = TOP_K):
    store = load_store()
    if store is None:
        return []
    index, chunks, model, info = store
    q = model.encode([info["query_prefix"] + query], normalize_embeddings=info["normalize"]).astype("float32")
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


def is_multilingual():
    """False when the index was built with an English-only model (then non-English questions are translated first)."""
    store = load_store()
    return True if store is None else bool(store[3].get("multilingual", True))


def kb_status():
    """{'state': 'ok' | 'missing' | 'error', ...} for the sidebar."""
    if not index_exists():
        return {"state": "missing"}
    try:
        store = load_store()
        return {"state": "ok", "chunks": len(store[1]), "model": store[3]["model"]}
    except Exception as e:  # e.g. embedding model could not be downloaded
        return {"state": "error", "error": f"{type(e).__name__}: {e}"}
