"""Language handling: UI strings (English, Roman Urdu, Urdu) and simple language detection."""
import re

LANG_OPTIONS = {"auto": "Auto", "en": "English", "rur": "Roman Urdu", "ur": "اردو"}
LANG_NAMES = {
    "en": "English",
    "rur": "Roman Urdu (Urdu written in Latin script)",
    "ur": "Urdu (written in Urdu/Arabic script)",
}

_ROMAN_MARKERS = {
    "mera", "meri", "mere", "hamara", "hamari", "bachcha", "bachha", "bacha", "bachay", "bachon",
    "bachi", "bachchi", "beta", "beti", "hai", "hain", "hota", "hoti", "nahi", "nahin", "kya", "kyun",
    "kyon", "kaise", "kaisay", "karta", "karti", "karte", "karna", "karein", "kare", "bohat", "bahut",
    "ghussa", "parhai", "padhai", "sunta", "sunti", "jawab", "zid", "zidd", "chahiye", "raha", "rahi",
    "rahe", "aap", "tum", "unhein", "usay", "usko", "isko", "lekin", "magar", "aur", "kar",
}


def _is_urdu_char(c):
    o = ord(c)
    return 0x0600 <= o <= 0x06FF or 0x0750 <= o <= 0x077F or 0xFB50 <= o <= 0xFDFF or 0xFE70 <= o <= 0xFEFF


def detect_lang(text):
    letters = [c for c in text if c.isalpha()]
    if not letters:
        return "en"
    if sum(_is_urdu_char(c) for c in letters) / len(letters) > 0.3:
        return "ur"
    words = set(re.findall(r"[a-z]+", text.lower()))
    if len(words & _ROMAN_MARKERS) >= 2:
        return "rur"
    return "en"


UI = {
    "en": {
        "title": "🌱 Parvarish Coach",
        "tagline": "Evidence-based communication coaching for parents of children and teens",
        "disclaimer": "General parenting guidance only — not medical or psychological advice. If you are worried about your child's health, development or safety, please speak with a pediatrician or a qualified professional.",
        "age": "Child's age", "module": "What do you need?", "language": "Language",
        "web": "Search trusted websites live", "placeholder": "Describe what's happening…",
        "sources": "Sources", "thinking": "Preparing your answer…",
        "welcome": "Tell me what is happening with your child and I'll suggest calm, practical words and steps.",
        "limit": "You've reached the hourly limit for this session. Please try again later.",
        "busy": "The shared daily limit has been reached. Please come back tomorrow.",
        "unavailable": "The assistant is temporarily unavailable. Please try again in a minute.",
        "no_sources": "No knowledge sources are available. Add a SERPER_API_KEY for live search of trusted websites, or build the index (see README).",
        "no_index": "The knowledge base is not set up yet. Run scripts/ingest.py (see README) and redeploy.",
        "age_labels": {"0-2": "0–2 years (infant/toddler)", "3-5": "3–5 years (preschool)",
                       "6-12": "6–12 years (school age)", "13-18": "13–18 years (teen)"},
        "modules": {"coach": "Situation coach", "script": "Say this, not that", "habit": "Weekly habit goal"},
        "helplines": "Helplines",
    },
    "rur": {
        "title": "🌱 Parvarish Coach",
        "tagline": "Bachon aur nojawanon ke walidain ke liye saboot par mabni rehnumai",
        "disclaimer": "Yeh sirf aam parenting rehnumai hai, tibbi ya nafsiyati mashwara nahi. Agar aap ko bachay ki sehat, nashonuma ya hifazat ke bare mein fikr ho to kisi mahir-e-atfal ya mustanad mahir se rujoo karein.",
        "age": "Bachay ki umar", "module": "Aap ko kis cheez mein madad chahiye?", "language": "Zubaan",
        "web": "Mu'tabar websites par live talash karein", "placeholder": "Batayein kya ho raha hai…",
        "sources": "Mawakhiz", "thinking": "Jawab tayyar ho raha hai…",
        "welcome": "Mujhe batayein aap ke bachay ke sath kya ho raha hai, aur aap ko pur-sukoon alfaaz aur amali qadam mil jayein ge.",
        "limit": "Is session ki ghantay wali had poori ho gayi hai. Meharbani karke baad mein koshish karein.",
        "busy": "Aaj ki mushtarka had poori ho gayi hai. Kal dobara aayein.",
        "unavailable": "Assistant filhaal dastiyab nahi. Ek minute baad dobara koshish karein.",
        "no_sources": "Koi maloomati zarai dastiyab nahi. Mu'tabar websites par live talash ke liye SERPER_API_KEY shamil karein, ya index banayein (README dekhein).",
        "no_index": "Maloomat ka zakheera abhi tayyar nahi. scripts/ingest.py chalayein (README dekhein) aur dobara deploy karein.",
        "age_labels": {"0-2": "0–2 saal (chhota bachcha)", "3-5": "3–5 saal (pre-school)",
                       "6-12": "6–12 saal (school ki umar)", "13-18": "13–18 saal (nojawan)"},
        "modules": {"coach": "Soorat-e-haal coach", "script": "Yeh kahein, woh nahi", "habit": "Haftawar aadat ka hadaf"},
        "helplines": "Helplines",
    },
    "ur": {
        "title": "🌱 پرورش کوچ",
        "tagline": "بچوں اور نوعمروں کے والدین کے لیے ثبوت پر مبنی رہنمائی",
        "disclaimer": "یہ صرف عمومی رہنمائی ہے، طبی یا نفسیاتی مشورہ نہیں۔ اگر آپ کو بچے کی صحت، نشوونما یا حفاظت کی فکر ہو تو کسی ماہرِ اطفال یا مستند ماہر سے رجوع کریں۔",
        "age": "بچے کی عمر", "module": "آپ کو کس چیز میں مدد چاہیے؟", "language": "زبان",
        "web": "معتبر ویب سائٹس پر لائیو تلاش کریں", "placeholder": "بتائیں کیا ہو رہا ہے…",
        "sources": "حوالہ جات", "thinking": "جواب تیار ہو رہا ہے…",
        "welcome": "مجھے بتائیں آپ کے بچے کے ساتھ کیا ہو رہا ہے، اور آپ کو پُرسکون الفاظ اور عملی اقدامات مل جائیں گے۔",
        "limit": "اس سیشن کی گھنٹے والی حد پوری ہو گئی ہے۔ براہِ کرم بعد میں کوشش کریں۔",
        "busy": "آج کی مشترکہ حد پوری ہو گئی ہے۔ کل دوبارہ آئیں۔",
        "unavailable": "اسسٹنٹ فی الحال دستیاب نہیں۔ ایک منٹ بعد دوبارہ کوشش کریں۔",
        "no_sources": "کوئی معلوماتی ذریعہ دستیاب نہیں۔ معتبر ویب سائٹس پر لائیو تلاش کے لیے SERPER_API_KEY شامل کریں، یا انڈیکس بنائیں (README دیکھیں)۔",
        "no_index": "معلومات کا ذخیرہ ابھی تیار نہیں۔ scripts/ingest.py چلائیں (README دیکھیں) اور دوبارہ ڈیپلوئی کریں۔",
        "age_labels": {"0-2": "0–2 سال (ننھا بچہ)", "3-5": "3–5 سال (پری اسکول)",
                       "6-12": "6–12 سال (اسکول کی عمر)", "13-18": "13–18 سال (نوعمر)"},
        "modules": {"coach": "صورتِ حال کوچ", "script": "یہ کہیں، وہ نہیں", "habit": "ہفتہ وار عادت کا ہدف"},
        "helplines": "ہیلپ لائنز",
    },
}


def ui(code):
    return UI.get(code, UI["en"])
