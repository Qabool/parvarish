"""FAISS retrieval over your own indexed documents (optional: the app also works in live web mode)."""
import json

import streamlit as st

from .config import EMBED_MODEL, INDEX_DIR, TOP_K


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
