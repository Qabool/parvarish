import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
from core import web  # noqa: E402

HTML = """<html><body><nav>Menu menu menu menu menu menu menu menu menu menu menu menu</nav>
<main><h1>Responding to toddler tantrums</h1>
<p>Tantrums are a normal part of toddler development. Stay calm, name the feeling, and offer a simple choice when the storm passes.</p>
<p>Consistent routines for sleep and meals reduce the number of meltdowns because young children feel safe when the day is predictable and calm.</p>
<p>Unrelated paragraph about the history of a hospital building and its architecture over several decades and renovations of the wing.</p>
</main><footer>Footer footer footer footer footer footer footer footer footer footer</footer></body></html>"""


def test_is_trusted():
    assert web.is_trusted("https://www.who.int/publications/x")
    assert web.is_trusted("https://www.cdc.gov/parenting-toddlers/about")
    assert not web.is_trusted("https://www.healthychildren.org/English/a.aspx")   # AAP terms restrict AI use
    assert not web.is_trusted("https://www.aap.org/en/")
    assert not web.is_trusted("http://who.int/x")            # not https
    assert not web.is_trusted("https://evilwho.int/x")        # look-alike domain
    assert not web.is_trusted("https://who.int.evil.com/x")   # suffix trick
    assert not web.is_trusted("https://example.com/")


def test_html_extraction_and_ranking():
    text = web._html_text(HTML)
    assert "Menu menu" not in text and "Footer footer" not in text
    ps = web.to_passages(text, size=200)
    assert ps
    top = web.rank(ps, "toddler tantrums calm", 1)
    assert top and "antrum" in top[0][1]


def test_live_context_with_fakes():
    web.search_trusted = lambda q, n=6: [
        {"title": "Tantrums", "link": "https://www.healthychildren.org/a", "snippet": "snippet A"},
        {"title": "Blocked page", "link": "https://www.who.int/b", "snippet": "A fallback snippet about sleep routines for children."}]
    web.fetch_text = lambda url: web._html_text(HTML) if "healthychildren" in url else None
    out = web.live_context("toddler tantrums calm")
    assert out and all(c["url"] for c in out)
    assert any("snippet" in c["text"] for c in out)           # page that could not be fetched falls back to snippet
    assert any("antrum" in c["text"] for c in out)


if __name__ == "__main__":
    for n, f in list(globals().items()):
        if n.startswith("test_"):
            f(); print("ok", n)
