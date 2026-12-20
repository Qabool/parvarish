"""Helpers for building the knowledge base. Pure Python (pypdf only): no embedding libraries needed."""
import hashlib
import re
from collections import Counter
from pathlib import Path


def parse_pages(spec, total):
    """'5-40, 45, 60-' -> set of 1-based page numbers. None / '' / 'all' means every page."""
    if spec in (None, "", "all"):
        return set(range(1, total + 1))
    out = set()
    for part in str(spec).split(","):
        part = part.strip()
        if not part:
            continue
        if "-" in part:
            a, b = part.split("-", 1)
            lo = int(a) if a.strip() else 1
            hi = int(b) if b.strip() else total
            out.update(range(max(lo, 1), min(hi, total) + 1))
        else:
            n = int(part)
            if 1 <= n <= total:
                out.add(n)
    return out


def _norm(line):
    return re.sub(r"\d+", "#", line.lower()).strip()


def strip_boilerplate(pages):
    """Remove running headers/footers (lines repeated on many pages) and bare page numbers."""
    n = len(pages)
    by_page = {p: [l.strip() for l in t.splitlines() if l.strip()] for p, t in pages.items()}
    common = set()
    if n >= 8:
        counts = Counter()
        for ls in by_page.values():
            counts.update({_norm(l) for l in ls[:3] + ls[-3:]})
        common = {l for l, c in counts.items() if c >= max(4, 0.4 * n)}
    out = {}
    for p, ls in by_page.items():
        keep = [l for l in ls if _norm(l) not in common and not re.fullmatch(r"(page\s*)?\d{1,4}", l.lower())]
        out[p] = "\n".join(keep)
    return out


def is_heading(line):
    l = line.strip()
    if not (4 <= len(l) <= 80) or l.endswith((".", ",", ";", ":")) or l[0].isdigit():
        return False
    words = l.split()
    if len(words) > 10:
        return False
    if l.isupper():
        return True
    caps = sum(w[:1].isupper() for w in words)
    return len(words) <= 8 and caps >= max(1, len(words) - 1)


def flatten(text):
    t = re.sub(r"-\n(?=[a-z])", "", text)
    return re.sub(r"\s+", " ", t).strip()


def chunk_text(text, size=850, overlap=150, min_len=200):
    out, i = [], 0
    while i < len(text):
        j = min(i + size, len(text))
        if j < len(text):
            k = text.rfind(". ", i + size // 2, j)
            if k != -1:
                j = k + 1
        piece = text[i:j].strip()
        if len(piece) >= min_len:
            out.append(piece)
        if j >= len(text):
            break
        i = max(j - overlap, i + 1)
    return out


def looks_like_references(t):
    low = t.lower()
    score = low.count("doi") + low.count("et al") + low.count("http") + len(re.findall(r"\(\d{4}\)", t)) + len(re.findall(r"\b(?:19|20)\d{2};", t))
    return score >= 5


def alpha_ratio(t):
    return sum(c.isalpha() for c in t) / max(len(t), 1)


def urdu_ratio(t):
    letters = [c for c in t if c.isalpha()]
    if not letters:
        return 0.0
    return sum(0x0600 <= ord(c) <= 0x06FF or 0xFB50 <= ord(c) <= 0xFDFF or 0xFE70 <= ord(c) <= 0xFEFF for c in letters) / len(letters)


_STOP = set("the of and to in a is that for with as are be by on or this it from can their have not at an which they children child "
            "parents your you was were been has also may who more other such these when how what".split())


def scrub_ocr(text):
    """Drop obvious OCR junk tokens (mirrored margin text, letter+digit codes, vowel-less long words)."""
    keep = []
    for tok in text.split():
        core = re.sub(r"[^A-Za-z0-9]", "", tok)
        letters = re.sub(r"[^A-Za-z]", "", tok)
        if any(ch in tok for ch in "¥¢§|\\"):
            continue
        if core and any(c.isdigit() for c in core) and any(c.isalpha() for c in core) and core.upper() == core and len(core) >= 4:
            continue  # e.g. G39V, N3YGTIHD, SdIHSNOILV134 (mixed case caught below)
        if re.search(r"[a-z][A-Z]{2,}[a-z]?\d|\d[A-Za-z]{3,}\d", core):
            continue
        if len(letters) >= 7 and sum(c in "aeiouyAEIOUY" for c in letters) / len(letters) < 0.2:
            continue
        keep.append(tok)
    # mirrored margin text leaves a run of upper-case gibberish at the start of a chunk: drop it
    def upperish(t):
        letters = re.sub(r"[^A-Za-z]", "", t)
        return bool(letters) and sum(c.isupper() for c in letters) / len(letters) >= 0.6

    def vowel_poor(t):
        letters = re.sub(r"[^A-Za-z]", "", t)
        return len(letters) >= 3 and sum(c in "aeiouyAEIOUY" for c in letters) / len(letters) <= 0.25

    i = 0
    while i < len(keep) and upperish(keep[i]):
        i += 1
    if i >= 6 and any(vowel_poor(t) for t in keep[:i]):
        keep = keep[i:]
    return " ".join(keep)


def garbled(t, min_len=80):
    """True for OCR noise: too short, too few letters, or hardly any common English words."""
    if len(t.strip()) < min_len:
        return True
    if alpha_ratio(t) < 0.65:
        return True
    if urdu_ratio(t) > 0.3:
        return False
    toks = re.findall(r"[A-Za-z]+", t)
    return sum(w.lower() in _STOP for w in toks) / max(len(toks), 1) < 0.12


def extract_pages(path):
    path = Path(path)
    if path.suffix.lower() == ".pdf":
        from pypdf import PdfReader
        return {i + 1: (p.extract_text() or "") for i, p in enumerate(PdfReader(str(path)).pages)}
    return {1: path.read_text(encoding="utf-8", errors="ignore")}


def outline_of(path):
    """PDF bookmarks as (depth, title, page). Often the quickest way to choose page ranges."""
    from pypdf import PdfReader
    r = PdfReader(str(path))
    out = []

    def walk(items, depth=0):
        for it in items:
            if isinstance(it, list):
                walk(it, depth + 1)
            else:
                try:
                    out.append((depth, str(it.title), r.get_destination_page_number(it) + 1))
                except Exception:
                    pass
    try:
        walk(r.outline)
    except Exception:
        pass
    return out


def build_rows_for_file(path, meta, size=850):
    """Turn one source file into citable chunks. Returns (rows, stats)."""
    path = Path(path)
    is_pdf = path.suffix.lower() == ".pdf"
    pages = extract_pages(path)
    cleaned = strip_boilerplate(pages)
    total = len(pages)
    sections = meta.get("sections") or [{"pages": meta.get("pages", "all"), "age_bands": meta.get("age_bands", ["all"])}]
    base = {k: meta.get(k, "") for k in ("title", "publisher", "year", "url")}
    base["title"] = base["title"] or path.stem
    rows, stats, seen, heading = [], Counter(), set(), ""
    for sec in sections:
        bands = sec.get("age_bands", meta.get("age_bands", ["all"]))
        for n in sorted(parse_pages(sec.get("pages", "all"), total)):
            text = cleaned.get(n, "")
            if len(text) < 100:
                stats["pages_without_text"] += 1
                continue
            for ln in text.splitlines():
                if is_heading(ln):
                    heading = ln.strip()
            for c in chunk_text(scrub_ocr(flatten(text)), size):
                if looks_like_references(c):
                    stats["dropped_references"] += 1
                    continue
                if garbled(c):
                    stats["dropped_low_text"] += 1
                    continue
                if re.search(r"\.{5,}", c):
                    stats["dropped_contents_page"] += 1
                    continue
                key = hashlib.md5(re.sub(r"\W+", "", c.lower())[:200].encode()).hexdigest()
                if key in seen:
                    stats["dropped_duplicates"] += 1
                    continue
                seen.add(key)
                body = c if (not heading or heading.lower() in c.lower()[:120]) else f"{heading}. {c}"
                rows.append({**base, "page": n if is_pdf else None, "section": sec.get("label", ""),
                             "age_bands": bands, "lang": "ur" if urdu_ratio(c) > 0.3 else "en", "text": body})
                stats["kept"] += 1
    return rows, stats
