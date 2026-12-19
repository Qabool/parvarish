"""Build the FAISS index from PDFs / text files.

Usage (from the repo root):
    1. Put documents in data/sources/  (PDF, .txt or .md)
    2. Copy data/sources.example.json to data/sources.json and describe each file
    3. python scripts/ingest.py

Outputs index/faiss.index and index/chunks.json. Commit both, then redeploy.
If you build embeddings elsewhere, keep the SAME model (core/config.py -> EMBED_MODEL), use the
"passage: " prefix, normalise vectors, use an inner-product index, and keep chunks.json row-aligned.
"""
import json
import re
import sys
from pathlib import Path

import faiss
import numpy as np
from pypdf import PdfReader
from sentence_transformers import SentenceTransformer

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from core.config import EMBED_MODEL, INDEX_DIR, MAX_CHUNK_CHARS  # noqa: E402

SRC_DIR = ROOT / "data" / "sources"
META_FILE = ROOT / "data" / "sources.json"


def clean(t):
    t = re.sub(r"-\n(?=\w)", "", t)
    return re.sub(r"\s+", " ", t).strip()


def chunk(text, size=MAX_CHUNK_CHARS, overlap=150):
    out, i = [], 0
    while i < len(text):
        j = min(i + size, len(text))
        if j < len(text):
            k = text.rfind(". ", i + size // 2, j)
            if k != -1:
                j = k + 1
        piece = text[i:j].strip()
        if len(piece) >= 200:
            out.append(piece)
        if j >= len(text):
            break
        i = max(j - overlap, i + 1)
    return out


def pages(path):
    if path.suffix.lower() == ".pdf":
        for n, p in enumerate(PdfReader(str(path)).pages, 1):
            yield n, clean(p.extract_text() or "")
    else:
        yield None, clean(path.read_text(encoding="utf-8", errors="ignore"))


def main():
    meta = json.loads(META_FILE.read_text(encoding="utf-8")) if META_FILE.exists() else {}
    files = sorted(p for p in SRC_DIR.iterdir() if p.suffix.lower() in {".pdf", ".txt", ".md"})
    if not files:
        sys.exit(f"No documents found in {SRC_DIR}")

    rows = []
    for f in files:
        m = meta.get(f.name)
        if not m:
            print(f"WARNING: {f.name} not listed in data/sources.json -> using filename, all age bands")
            m = {}
        info = {"title": m.get("title", f.stem), "publisher": m.get("publisher", ""),
                "year": m.get("year", ""), "age_bands": m.get("age_bands", ["all"])}
        n_before = len(rows)
        for page_no, text in pages(f):
            for c in chunk(text):
                rows.append({**info, "page": page_no, "text": c})
        print(f"{f.name}: {len(rows) - n_before} chunks")

    print(f"Embedding {len(rows)} chunks with {EMBED_MODEL} …")
    model = SentenceTransformer(EMBED_MODEL)
    vecs = model.encode(["passage: " + r["text"] for r in rows], batch_size=32,
                        normalize_embeddings=True, show_progress_bar=True).astype("float32")
    index = faiss.IndexFlatIP(vecs.shape[1])
    index.add(vecs)

    INDEX_DIR.mkdir(exist_ok=True)
    faiss.write_index(index, str(INDEX_DIR / "faiss.index"))
    (INDEX_DIR / "chunks.json").write_text(json.dumps(rows, ensure_ascii=False), encoding="utf-8")
    print(f"Done: {index.ntotal} vectors saved to {INDEX_DIR}")


if __name__ == "__main__":
    main()
