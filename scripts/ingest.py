"""Build and check the FAISS knowledge base.

  python scripts/ingest.py inspect [--pages] [--sample N]   look inside your PDFs before choosing page ranges
  python scripts/ingest.py build                            build index/faiss.index + index/chunks.json
  python scripts/ingest.py search "toddler tantrums" --age 3-5   test what the app would retrieve

Only files listed in data/sources.json are indexed (so nothing is embedded by accident).
"""
import argparse
import datetime
import json
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from core.config import EMBED_MODEL, INDEX_DIR  # noqa: E402
from core.ingest_utils import (build_rows_for_file, extract_pages, outline_of, strip_boilerplate,  # noqa: E402
                               urdu_ratio)

SRC_DIR = ROOT / "data" / "sources"
META_FILE = ROOT / "data" / "sources.json"


def source_files():
    return sorted(p for p in SRC_DIR.iterdir() if p.suffix.lower() in {".pdf", ".txt", ".md"})


def load_meta():
    if not META_FILE.exists():
        sys.exit("data/sources.json not found. Copy data/sources.example.json to data/sources.json and edit it.")
    return {k: v for k, v in json.loads(META_FILE.read_text(encoding="utf-8")).items() if not k.startswith("_")}


# ---------------------------------------------------------------- inspect
def cmd_inspect(args):
    files = source_files()
    if not files:
        sys.exit(f"No documents in {SRC_DIR}")
    for f in files:
        pages = extract_pages(f)
        text_all = " ".join(pages.values())
        low = [n for n, t in pages.items() if len(t.strip()) < 150]
        print("=" * 78)
        print(f"{f.name}: {len(pages)} pages, {len(text_all):,} characters, Urdu-script share {urdu_ratio(text_all):.0%}")
        if low:
            print(f"  pages with almost no text (blank, images or scans): {low[:30]}{' ...' if len(low) > 30 else ''}")
        if f.suffix.lower() == ".pdf":
            outline = outline_of(f)
            if outline:
                print("  Bookmarks (use these page numbers in sources.json):")
                for depth, title, page in outline[:80]:
                    print(f"   {'  ' * depth}p.{page:<4} {title[:70]}")
            else:
                print("  No bookmarks found. Use --pages to scan page by page.")
        if args.pages:
            cleaned = strip_boilerplate(pages)
            for n, t in cleaned.items():
                first = (t.splitlines() or [""])[0][:70]
                print(f"   p.{n:<4} {len(t):>6} chars  {first}")
        n = args.sample or max(1, len(pages) // 2)
        print(f"  Sample text of page {n} (check it reads correctly, especially for Urdu):")
        print("   " + (pages.get(n, "")[:500].replace("\n", "\n   ")))


# ---------------------------------------------------------------- build
def cmd_build(args):
    meta = load_meta()
    files = source_files()
    rows, report = [], {}
    for f in files:
        if f.name not in meta:
            print(f"SKIPPED {f.name}: not listed in data/sources.json")
            continue
        r, stats = build_rows_for_file(f, meta[f.name])
        rows += r
        report[f.name] = dict(stats)
        print(f"{f.name}: kept {stats['kept']} chunks | dropped: references {stats['dropped_references']}, "
              f"low-text {stats['dropped_low_text']}, contents {stats['dropped_contents_page']}, "
              f"duplicates {stats['dropped_duplicates']} | pages without text {stats['pages_without_text']}")
    missing = [k for k in meta if not (SRC_DIR / k).exists()]
    for k in missing:
        print(f"WARNING: sources.json lists {k} but the file is not in data/sources/")
    if not rows:
        sys.exit("Nothing to index.")

    import faiss
    from sentence_transformers import SentenceTransformer
    print(f"Embedding {len(rows)} chunks with {EMBED_MODEL} (first run downloads the model)…")
    model = SentenceTransformer(EMBED_MODEL)
    vecs = model.encode(["passage: " + r["text"] for r in rows], batch_size=32,
                        normalize_embeddings=True, show_progress_bar=True).astype("float32")
    assert vecs.shape[0] == len(rows)
    index = faiss.IndexFlatIP(vecs.shape[1])
    index.add(vecs)
    INDEX_DIR.mkdir(exist_ok=True)
    faiss.write_index(index, str(INDEX_DIR / "faiss.index"))
    (INDEX_DIR / "chunks.json").write_text(json.dumps(rows, ensure_ascii=False), encoding="utf-8")
    (INDEX_DIR / "meta.json").write_text(json.dumps({
        "model": EMBED_MODEL, "metric": "ip", "query_prefix": "query: ", "normalize": True, "multilingual": True,
        "built_utc": datetime.datetime.now(datetime.timezone.utc).isoformat(),
        "chunks": len(rows), "per_file": report,
        "age_bands": dict(Counter(b for r in rows for b in r["age_bands"]))}, indent=2), encoding="utf-8")
    print(f"Done: {index.ntotal} vectors. Now run:  python scripts/ingest.py search \"your question\" --age 3-5")


# ---------------------------------------------------------------- search (retrieval test)
def cmd_search(args):
    import faiss
    from sentence_transformers import SentenceTransformer
    index = faiss.read_index(str(INDEX_DIR / "faiss.index"))
    chunks = json.loads((INDEX_DIR / "chunks.json").read_text(encoding="utf-8"))
    info_path = INDEX_DIR / "meta.json"
    info = json.loads(info_path.read_text(encoding="utf-8")) if info_path.exists() else {}
    model = SentenceTransformer(info.get("model", EMBED_MODEL))
    q = model.encode([info.get("query_prefix", "query: ") + args.query],
                     normalize_embeddings=info.get("normalize", True)).astype("float32")
    scores, ids = index.search(q, 60)
    shown = 0
    for s, i in zip(scores[0], ids[0]):
        c = chunks[i]
        bands = c.get("age_bands") or ["all"]
        if args.age and "all" not in bands and args.age not in bands:
            continue
        print(f"\n[{s:.3f}] {c['title']} ({c['publisher']}), p.{c['page']}  bands={bands}")
        print("   " + c["text"][:260].replace("\n", " ") + "…")
        shown += 1
        if shown == args.k:
            break
    if not shown:
        print("No results for that age band.")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    a = sub.add_parser("inspect")
    a.add_argument("--pages", action="store_true", help="list every page with its character count")
    a.add_argument("--sample", type=int, help="page number to print as a text sample")
    a.set_defaults(fn=cmd_inspect)
    sub.add_parser("build").set_defaults(fn=cmd_build)
    s = sub.add_parser("search")
    s.add_argument("query")
    s.add_argument("--age", choices=["0-2", "3-5", "6-12", "13-18"])
    s.add_argument("-k", type=int, default=5)
    s.set_defaults(fn=cmd_search)
    args = ap.parse_args()
    args.fn(args)


if __name__ == "__main__":
    main()
