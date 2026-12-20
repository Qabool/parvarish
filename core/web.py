"""Live search of trusted websites (Serper) and live page fetching.

Safety rules: only https pages on the TRUSTED_DOMAINS allowlist are opened (also after redirects),
robots.txt is respected, downloads are size-capped, and results are cached briefly in memory.
"""
import io
import re
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from urllib.parse import urljoin, urlparse
from urllib.robotparser import RobotFileParser

import requests
from bs4 import BeautifulSoup

from .config import LIVE_PAGES, LIVE_PASSAGES, TRUSTED_DOMAINS, USER_AGENT, secret

HEADERS = {"User-Agent": USER_AGENT, "Accept-Language": "en"}
MAX_HTML = 1_500_000
MAX_PDF = 8_000_000
PDF_PAGES = 20
AGE_TERMS = {"0-2": "infant toddler", "3-5": "preschool child", "6-12": "school-age child", "13-18": "teenager adolescent"}
_STOP = set("a an and are as at be but by can do does for from had has have how into is it its me my of on or our so than "
            "that the their them then there these they this to was we what when where which who why will with you your".split())

_lock = threading.Lock()
_cache = {}  # key -> (expires_at, value)


def _cached(key, ttl, fn):
    now = time.time()
    with _lock:
        hit = _cache.get(key)
        if hit and hit[0] > now:
            return hit[1]
    val = fn()
    with _lock:
        if len(_cache) > 300:
            for k in sorted(_cache, key=lambda k: _cache[k][0])[:100]:
                _cache.pop(k, None)
        _cache[key] = (now + (ttl if val is not None else min(ttl, 600)), val)
    return val


def is_trusted(url):
    p = urlparse(url or "")
    host = (p.hostname or "").lower()
    return p.scheme == "https" and any(host == d or host.endswith("." + d) for d in TRUSTED_DOMAINS)


def _robots_ok(url):
    p = urlparse(url)
    base = f"{p.scheme}://{p.netloc}"

    def load():
        try:
            r = requests.get(base + "/robots.txt", headers=HEADERS, timeout=(4, 6))
            if r.status_code != 200:
                return None
            rp = RobotFileParser()
            rp.parse(r.text.splitlines())
            return rp
        except requests.RequestException:
            return None

    rp = _cached("robots:" + base, 24 * 3600, load)
    return True if rp is None else rp.can_fetch(USER_AGENT, url)


def _get(url):
    """GET with manual redirects so every hop stays on the allowlist. Returns (response, final_url) or (None, url)."""
    for _ in range(4):
        if not is_trusted(url):
            return None, url
        r = requests.get(url, headers=HEADERS, timeout=(4, 8), stream=True, allow_redirects=False)
        if r.status_code in (301, 302, 303, 307, 308):
            url = urljoin(url, r.headers.get("Location", ""))
            r.close()
            continue
        return r, url
    return None, url


def _html_text(html):
    soup = BeautifulSoup(html, "html.parser")
    for t in soup(["script", "style", "nav", "header", "footer", "aside", "form", "noscript", "svg"]):
        t.decompose()
    root = soup.find("main") or soup.find("article") or soup.body or soup
    lines = []
    for el in root.find_all(["h1", "h2", "h3", "p", "li"]):
        t = el.get_text(" ", strip=True)
        if len(t) > 40 or (el.name in ("h1", "h2", "h3") and t):
            lines.append(t)
    return "\n".join(lines)


def _pdf_text(data):
    from pypdf import PdfReader
    reader = PdfReader(io.BytesIO(data))
    return "\n".join((p.extract_text() or "") for p in reader.pages[:PDF_PAGES])


def _fetch_text(url):
    if not is_trusted(url) or not _robots_ok(url):
        return None
    try:
        r, final = _get(url)
        if r is None or r.status_code != 200:
            return None
        ctype = r.headers.get("Content-Type", "").lower()
        is_pdf = "pdf" in ctype or urlparse(final).path.lower().endswith(".pdf")
        limit = MAX_PDF if is_pdf else MAX_HTML
        buf = bytearray()
        for part in r.iter_content(65536):
            buf.extend(part)
            if len(buf) > limit:
                break
        r.close()
        if is_pdf:
            return None if len(buf) > limit else _pdf_text(bytes(buf))
        if "html" not in ctype and "text" not in ctype:
            return None
        return _html_text(bytes(buf).decode("utf-8", errors="ignore"))
    except Exception:
        return None


def fetch_text(url):
    return _cached("page:" + url, 6 * 3600, lambda: _fetch_text(url))


def to_passages(text, size=800):
    out, cur = [], ""
    for line in re.split(r"\n+", text or ""):
        line = re.sub(r"\s+", " ", line).strip()
        if not line:
            continue
        if cur and len(cur) + len(line) > size:
            out.append(cur)
            cur = ""
        cur = (cur + " " + line).strip()
        while len(cur) > size * 1.5:
            out.append(cur[:size])
            cur = cur[size:]
    if cur:
        out.append(cur)
    return [p for p in out if len(p) >= 150 and "cookie" not in p.lower()[:200]]


def _norm(w):
    return w[:-1] if w.endswith("s") and len(w) > 3 else w


def _words(s):
    return [_norm(w) for w in re.findall(r"[a-z]{3,}", s.lower()) if w not in _STOP]


def rank(passages, query, k):
    terms = set(_words(query))
    scored = []
    for p in passages:
        words = _words(p)
        hits = {w for w in words if w in terms}
        if hits:
            scored.append((len(hits) + 0.05 * sum(1 for w in words if w in terms), p))
    scored.sort(key=lambda x: -x[0])
    return scored[:k]


def add_age_terms(query, age):
    return (query.strip()[:200] + " " + AGE_TERMS.get(age, "")).strip()


def search_trusted(query, n=6):
    key = secret("SERPER_API_KEY")
    if not key:
        return []
    sites = " OR ".join(f"site:{d}" for d in TRUSTED_DOMAINS)

    def call():
        try:
            r = requests.post("https://google.serper.dev/search",
                              headers={"X-API-KEY": key, "Content-Type": "application/json"},
                              json={"q": f"{query} ({sites})", "num": n}, timeout=8)
            r.raise_for_status()
            return r.json().get("organic", [])
        except Exception:
            return None

    items = _cached("serper:" + query.lower(), 3600, call) or []
    return [it for it in items if is_trusted(it.get("link", ""))]


def live_context(query, n_pages=LIVE_PAGES, per_page=2, k=LIVE_PASSAGES):
    """Search trusted sites, open the top pages, and return the most relevant passages as citable chunks."""
    results = search_trusted(query)[:n_pages]
    if not results:
        return []
    with ThreadPoolExecutor(max_workers=max(1, len(results))) as ex:
        texts = list(ex.map(lambda it: fetch_text(it["link"]), results))
    cands = []
    for it, text in zip(results, texts):
        host = (urlparse(it["link"]).hostname or "").removeprefix("www.")
        base = {"title": it.get("title", ""), "publisher": host, "year": "", "page": None, "url": it["link"], "origin": "web"}
        got = rank(to_passages(text), query, per_page) if text else []
        if got:
            cands += [{**base, "text": p, "score": s} for s, p in got]
        elif it.get("snippet"):
            cands.append({**base, "text": it["snippet"], "score": 0.5})
    cands.sort(key=lambda c: -c["score"])
    return cands[:k]
