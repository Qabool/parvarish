import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
from core import ingest_utils as iu  # noqa: E402


def test_parse_pages():
    assert iu.parse_pages("5-7, 10", 20) == {5, 6, 7, 10}
    assert iu.parse_pages("18-", 20) == {18, 19, 20}
    assert iu.parse_pages("all", 3) == {1, 2, 3}
    assert iu.parse_pages("1-50", 4) == {1, 2, 3, 4}


def test_headings_and_references():
    assert iu.is_heading("RESPONSIVE CAREGIVING") and iu.is_heading("Positive Parenting Skills")
    assert not iu.is_heading("This is a normal sentence that ends with a full stop.")
    refs = "Smith J et al (2019) doi:10.1/x. Lee K et al (2020) doi:10.2/y. Chen et al (2018) http://x.org doi:3"
    assert iu.looks_like_references(refs)
    assert not iu.looks_like_references("Children need warm, predictable routines and calm responses from caregivers.")


def test_boilerplate_removed():
    pages = {i: f"WHO Parenting Guidelines {i}\n" + "\n".join(f"Body line {k} of page {i} " + "word" * (i * 8 + k) for k in range(8)) + f"\n{i}"
             for i in range(1, 11)}
    out = iu.strip_boilerplate(pages)
    assert all("WHO Parenting Guidelines" not in t for t in out.values())
    assert all(t.strip().startswith("Body line 0") for t in out.values())
    assert all(len(t.splitlines()) == 8 for t in out.values())


def test_build_rows_from_pdf(tmp_path):
    from reportlab.lib.pagesizes import A4
    from reportlab.pdfgen import canvas
    pdf = tmp_path / "doc.pdf"
    c = canvas.Canvas(str(pdf), pagesize=A4)
    body = ("Responsive caregiving means noticing a child's signals and answering warmly and promptly. "
            "Calm routines for sleep and play help young children feel safe, and brief, consistent limits teach self-control. ") * 6
    for n in range(1, 13):
        c.setFont("Helvetica", 9); c.drawString(50, 810, "Test Framework 2018"); c.drawString(50, 30, f"{n}")
        c.setFont("Helvetica", 11)
        if n == 2:
            c.drawString(50, 760, "Contents")
            for k in range(8):
                c.drawString(50, 740 - k * 16, f"Chapter {k} ........................................ {k + 3}")
        elif n == 12:
            c.drawString(50, 760, "References")
            for k in range(8):
                c.drawString(50, 740 - k * 14, f"Author{k} A et al (20{10 + k}) Title doi:10.1000/{k}")
        else:
            c.drawString(50, 770, "RESPONSIVE CAREGIVING")
            y, words, line = 750, body.split(), ""
            for w in words:
                if len(line) + len(w) > 85:
                    c.drawString(50, y, line); y -= 14; line = ""
                line += w + " "
                if y < 80:
                    break
            c.drawString(50, y, line)
        c.showPage()
    c.save()
    rows, stats = iu.build_rows_for_file(pdf, {"title": "T", "publisher": "P", "year": 2018, "age_bands": ["0-2"],
                                               "sections": [{"pages": "3-12", "age_bands": ["0-2"], "label": "core"}]})
    assert rows and stats["kept"] == len(rows)
    assert all(r["page"] and 3 <= r["page"] <= 12 for r in rows)          # page range respected
    assert not any("Test Framework 2018" in r["text"] for r in rows)       # running header removed
    assert stats["dropped_references"] >= 1                                 # reference page filtered
    assert all(r["age_bands"] == ["0-2"] and r["section"] == "core" for r in rows)
    assert len({r["text"] for r in rows}) == len(rows)                      # duplicates removed


if __name__ == "__main__":
    import tempfile
    for n, f in list(globals().items()):
        if n.startswith("test_"):
            f(pathlib.Path(tempfile.mkdtemp())) if "tmp_path" in f.__code__.co_varnames[:1] else f()
            print("ok", n)
