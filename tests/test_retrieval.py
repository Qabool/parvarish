"""Checks the shipped index files (alignment, metadata, age filtering) without needing the embedding model."""
import json
import pathlib
import sys

import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
ROOT = pathlib.Path(__file__).resolve().parent.parent


def test_index_files():
    import faiss
    from core import retrieval
    idx_path = ROOT / "index" / "faiss.index"
    if not idx_path.exists():
        print("skipped: no index built")
        return
    index = faiss.read_index(str(idx_path))
    chunks = json.loads((ROOT / "index" / "chunks.json").read_text(encoding="utf-8"))
    info = json.loads((ROOT / "index" / "meta.json").read_text(encoding="utf-8"))
    assert index.ntotal == len(chunks)
    for c in chunks:
        assert c["text"] and c["title"] and c["publisher"] and c["age_bands"]
        assert set(c["age_bands"]) <= {"all", "0-2", "3-5", "6-12", "13-18"}

    class Fake:  # returns the stored vector of chunk 7 so we can verify ranking and age filtering
        def encode(self, texts, normalize_embeddings=False):
            return np.array([index.reconstruct(7)])

    retrieval.load_store = lambda: (index, chunks, Fake(), info)
    target_bands = chunks[7]["age_bands"]
    band = "3-5" if "all" in target_bands else target_bands[0]
    out = retrieval.search("anything", band, k=3)
    assert out and out[0]["text"] == chunks[7]["text"]
    other = [b for b in ("0-2", "3-5", "6-12", "13-18") if b not in target_bands and "all" not in target_bands]
    if other:
        assert all(c["text"] != chunks[7]["text"] for c in retrieval.search("anything", other[0], k=5))


if __name__ == "__main__":
    test_index_files()
    print("ok test_index_files")
