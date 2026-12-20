"""Convert a LangChain FAISS folder (index.faiss + index.pkl) into this app's format, cleaning it on the way.

  python scripts/convert_langchain_index.py path/to/parvarish_faiss_index [--model sentence-transformers/all-MiniLM-L6-v2]

Reads data/sources.json (same file names as in your Colab run, e.g. "iso_document_1.pdf") for the real title,
publisher, year, url, age bands and page ranges. Removes OCR noise, reference lists, contents pages, duplicates and
pages outside the ranges you list. No re-embedding is needed: kept vectors are copied from the original index.
The pickle is read with a restricted loader that never imports LangChain or runs its code.
"""
import argparse
import collections
import datetime
import hashlib
import json
import pickle
import re
import sys
from pathlib import Path

import faiss
import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from core.config import INDEX_DIR  # noqa: E402
from core.ingest_utils import garbled, looks_like_references, parse_pages, scrub_ocr, urdu_ratio  # noqa: E402


class _Stub:
    def __init__(self, *a, **k):
        pass

    def __setstate__(self, state):
        self.state = state


class _SafeUnpickler(pickle.Unpickler):
    def find_class(self, module, name):
        if module == "builtins":
            return getattr(__import__("builtins"), name)
        if module == "collections" and name == "OrderedDict":
            return collections.OrderedDict
        return type(name, (_Stub,), {})


def load_langchain(folder):
    folder = Path(folder)
    index = faiss.read_index(str(folder / "index.faiss"))
    with open(folder / "index.pkl", "rb") as f:
        docstore, id_map = _SafeUnpickler(f).load()
    docs = docstore.state["_dict"]
    order = [id_map[k] for k in sorted(id_map)]
    rows = []
    for did in order:
        d = docs[did].state["__dict__"]
        rows.append({"text": d["page_content"], "meta": d["metadata"]})
    if index.ntotal != len(rows):
        sys.exit(f"Index has {index.ntotal} vectors but {len(rows)} documents. The files do not belong together.")
    return index, rows


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("folder")
    ap.add_argument("--model", default="sentence-transformers/all-MiniLM-L6-v2",
                    help="embedding model used in Colab (queries must use the same one)")
    args = ap.parse_args()

    meta = {k: v for k, v in json.loads((ROOT / "data" / "sources.json").read_text(encoding="utf-8")).items()
            if not k.startswith("_")}
    index, rows = load_langchain(args.folder)
    vecs = index.reconstruct_n(0, index.ntotal)
    print(f"Loaded {index.ntotal} vectors (dim {index.d}) and {len(rows)} chunks.")

    keep, out, stats, seen = [], [], collections.defaultdict(collections.Counter), set()
    for i, r in enumerate(rows):
        f = r["meta"].get("source_file", "?")
        st = stats[f]
        st["total"] += 1
        m = meta.get(f)
        if not m:
            st["dropped_unlisted_file"] += 1
            continue
        page = int(r["meta"].get("page", 0))
        sections = m.get("sections") or [{"pages": m.get("pages", "all"), "age_bands": m.get("age_bands", ["all"])}]
        sec = next((s for s in sections if page in parse_pages(s.get("pages", "all"), 10_000)), None)
        if sec is None:
            st["dropped_outside_page_ranges"] += 1
            continue
        t = scrub_ocr(" ".join(r["text"].split()))
        if looks_like_references(t):
            st["dropped_references"] += 1
            continue
        if garbled(t):
            st["dropped_ocr_noise"] += 1
            continue
        if re.search(r"\.{5,}", t):
            st["dropped_contents_page"] += 1
            continue
        key = hashlib.md5(re.sub(r"\W+", "", t.lower())[:200].encode()).hexdigest()
        if key in seen:
            st["dropped_duplicates"] += 1
            continue
        seen.add(key)
        st["kept"] += 1
        keep.append(i)
        out.append({"text": " ".join(t.split()), "title": m.get("title", f), "publisher": m.get("publisher", ""),
                    "year": m.get("year", ""), "url": m.get("url", ""), "page": page, "section": sec.get("label", ""),
                    "age_bands": sec.get("age_bands", m.get("age_bands", ["all"])),
                    "lang": "ur" if urdu_ratio(t) > 0.3 else "en"})

    for f, st in sorted(stats.items()):
        print(f"{f}: {st['total']} chunks -> kept {st['kept']} | " +
              ", ".join(f"{k.replace('dropped_', '')} {v}" for k, v in st.items() if k.startswith("dropped_")))
    if not out:
        sys.exit("Nothing kept. Check data/sources.json.")

    new = faiss.IndexFlatL2(index.d) if index.metric_type == faiss.METRIC_L2 else faiss.IndexFlatIP(index.d)
    new.add(np.ascontiguousarray(vecs[keep]))
    assert new.ntotal == len(out)
    INDEX_DIR.mkdir(exist_ok=True)
    faiss.write_index(new, str(INDEX_DIR / "faiss.index"))
    (INDEX_DIR / "chunks.json").write_text(json.dumps(out, ensure_ascii=False), encoding="utf-8")
    (INDEX_DIR / "meta.json").write_text(json.dumps({
        "model": args.model, "metric": "l2" if index.metric_type == faiss.METRIC_L2 else "ip",
        "query_prefix": "", "normalize": False, "multilingual": "multilingual" in args.model.lower() or "e5" in args.model.lower(),
        "built_utc": datetime.datetime.now(datetime.timezone.utc).isoformat(), "chunks": len(out),
        "converted_from": "langchain-faiss"}, indent=2), encoding="utf-8")
    print(f"\nWrote {new.ntotal} chunks to {INDEX_DIR}")


if __name__ == "__main__":
    main()
