import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
from core import lang, safety  # noqa: E402


def test_safety_flags():
    assert safety.check("I want to die") == "crisis"
    assert safety.check("mera beta khudkushi ki baat karta hai") == "crisis"
    assert safety.check("میرا بیٹا خودکشی کی بات کرتا ہے") == "crisis"
    assert safety.check("I hit my child yesterday") == "harm"
    assert safety.check("bachay ko thappar maarna theek hai?") == "harm"
    assert safety.check("بچے کو مارنا ٹھیک ہے؟") == "harm"
    assert safety.check("best diet plan to lose weight for my 10 year old") == "diet"
    assert safety.check("mere bete ka wazan kam kaise karun") == "diet"
    assert safety.check("what dose of paracetamol") == "medical"


def test_safety_allows_normal_questions():
    for q in ["My 4 year old has tantrums at bedtime", "mera bachcha parhai nahi karta",
              "میرا بچہ ضد کرتا ہے", "My teen won't talk to me", "I hit my limit with screen time fights"]:
        assert safety.check(q) is None, q


def test_detect_lang():
    assert lang.detect_lang("My son refuses to sleep") == "en"
    assert lang.detect_lang("mera bachcha bohat ghussa karta hai") == "rur"
    assert lang.detect_lang("میرا بچہ بہت غصہ کرتا ہے") == "ur"


def test_messages_complete():
    for cat in safety.MESSAGES:
        for code in ("en", "rur", "ur"):
            assert safety.message(cat, code)




def test_starters_are_safe_and_detected():
    for code, bands in lang.STARTERS.items():
        for band, items in bands.items():
            assert len(items) == 3
            for q in items:
                assert safety.check(q) is None, q
                assert lang.detect_lang(q) == code, (code, q)


if __name__ == "__main__":
    for name, fn in list(globals().items()):
        if name.startswith("test_"):
            fn()
            print("ok", name)
