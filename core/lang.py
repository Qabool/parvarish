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


# ---------------- extra strings for the redesigned interface ----------------
_EXTRA = {
    "en": {
        "age_short": {"0-2": "0–2 yrs", "3-5": "3–5 yrs", "6-12": "6–12 yrs", "13-18": "13–18 yrs"},
        "module_help": {"coach": "Understand what is going on and what to try",
                        "script": "Ready-to-use sentences for the moment",
                        "habit": "One small practice for the week"},
        "badges": ["Evidence-based", "Cited sources", "English · Roman Urdu · اردو"],
        "new_chat": "New conversation", "download": "Save answer", "try": "Try one of these",
        "searching": "Searching trusted sources…", "writing": "Writing your answer…", "done": "Done",
        "about": "**How it works**\n\n- Answers draw on WHO, UNICEF, AAP and other recognised sources.\n- Every answer shows its sources.\n- Safety-related messages get a fixed, reviewed reply.",
        "privacy": "Your messages are not stored by this app. They are processed by Groq, and by Serper when live search is on.",
    },
    "rur": {
        "age_short": {"0-2": "0–2 saal", "3-5": "3–5 saal", "6-12": "6–12 saal", "13-18": "13–18 saal"},
        "module_help": {"coach": "Samjhein kya ho raha hai aur kya karein",
                        "script": "Usi waqt kaam aane wale jumlay",
                        "habit": "Is hafte ke liye aik chhoti aadat"},
        "badges": ["Saboot par mabni", "Hawala-jaat ke sath", "English · Roman Urdu · اردو"],
        "new_chat": "Nayi guftagu", "download": "Jawab mehfooz karein", "try": "Inmein se koi aazmayein",
        "searching": "Mu'tabar mawakhiz mein talash ho rahi hai…", "writing": "Jawab likha ja raha hai…", "done": "Mukammal",
        "about": "**Yeh kaise kaam karta hai**\n\n- Jawab WHO, UNICEF, AAP aur dusre mu'tabar mawakhiz par mabni hain.\n- Har jawab ke sath uske mawakhiz dikhaye jate hain.\n- Hifazat se mutalliq paigham par pehle se manzoor shuda jawab diya jata hai.",
        "privacy": "Is app mein aap ke paighamat mehfooz nahi kiye jate. Unhein Groq, aur live talash on ho to Serper, process karte hain.",
    },
    "ur": {
        "age_short": {"0-2": "0–2 سال", "3-5": "3–5 سال", "6-12": "6–12 سال", "13-18": "13–18 سال"},
        "module_help": {"coach": "سمجھیں کیا ہو رہا ہے اور کیا کریں",
                        "script": "اسی وقت کام آنے والے جملے",
                        "habit": "اس ہفتے کے لیے ایک چھوٹی عادت"},
        "badges": ["ثبوت پر مبنی", "حوالہ جات کے ساتھ", "English · Roman Urdu · اردو"],
        "new_chat": "نئی گفتگو", "download": "جواب محفوظ کریں", "try": "ان میں سے کوئی آزمائیں",
        "searching": "معتبر ذرائع میں تلاش ہو رہی ہے…", "writing": "جواب لکھا جا رہا ہے…", "done": "مکمل",
        "about": "**یہ کیسے کام کرتا ہے**\n\n- جوابات WHO، UNICEF، AAP اور دیگر معتبر ذرائع پر مبنی ہیں۔\n- ہر جواب کے ساتھ اس کے حوالہ جات دکھائے جاتے ہیں۔\n- حفاظت سے متعلق پیغام پر پہلے سے منظور شدہ جواب دیا جاتا ہے۔",
        "privacy": "اس ایپ میں آپ کے پیغامات محفوظ نہیں کیے جاتے۔ انہیں Groq، اور لائیو تلاش آن ہو تو Serper، پراسیس کرتے ہیں۔",
    },
}
for _code, _extra in _EXTRA.items():
    UI[_code].update(_extra)

STARTERS = {
    "en": {
        "0-2": ["My toddler has meltdowns when I say no", "My 18-month-old refuses to go to bed", "How do I respond when my toddler bites or hits other kids?"],
        "3-5": ["My 4-year-old says no to everything", "My preschooler is shy and won't talk to other kids", "How do I handle tantrums in public?"],
        "6-12": ["My child refuses to do homework", "My 8-year-old and her brother fight all the time", "How can I reduce screen-time battles?"],
        "13-18": ["My teenager has stopped talking to me", "My 15-year-old is always on his phone", "How do I talk to my teen about grades without a fight?"],
    },
    "rur": {
        "0-2": ["Mera chhota bachcha 'nahi' sun kar rone lagta hai", "Mera 18 mahine ka bachcha sone se inkaar karta hai", "Bachcha dusron ko kaat leta hai, kya karun?"],
        "3-5": ["Mera 4 saal ka bachcha har baat par nahi kehta hai", "Mera bachcha sharmeela hai aur dusre bachon se baat nahi karta", "Bazaar mein bachcha zid kare to kya karun?"],
        "6-12": ["Mera bachcha homework karne se inkaar karta hai", "Mere bachay aapas mein bohat larte hain", "Mobile ki zid kaise kam karun?"],
        "13-18": ["Mera beta mujh se baat nahi karta", "Meri beti hamesha mobile par rehti hai", "Parhai ke bare mein jhagray ke baghair baat kaise karun?"],
    },
    "ur": {
        "0-2": ["جب میں منع کروں تو میرا ننھا بچہ رونے لگتا ہے", "میرا 18 ماہ کا بچہ سونے سے انکار کرتا ہے", "بچہ دوسروں کو کاٹ لیتا ہے، میں کیا کروں؟"],
        "3-5": ["میرا 4 سال کا بچہ ہر بات پر نہیں کہتا ہے", "میرا بچہ شرمیلا ہے اور دوسرے بچوں سے بات نہیں کرتا", "بازار میں بچہ ضد کرے تو کیا کروں؟"],
        "6-12": ["میرا بچہ ہوم ورک کرنے سے انکار کرتا ہے", "میرے بچے آپس میں بہت لڑتے ہیں", "موبائل کی ضد کیسے کم کروں؟"],
        "13-18": ["میرا بیٹا مجھ سے بات نہیں کرتا", "میری بیٹی ہر وقت موبائل پر رہتی ہے", "پڑھائی کے بارے میں جھگڑے کے بغیر بات کیسے کروں؟"],
    },
}


_MODULE_SHORT = {
    "en": {"coach": "Coach", "script": "Say this", "habit": "Habit goal"},
    "rur": {"coach": "Coach", "script": "Yeh kahein", "habit": "Aadat"},
    "ur": {"coach": "کوچ", "script": "یہ کہیں", "habit": "عادت"},
}
for _code, _m in _MODULE_SHORT.items():
    UI[_code]["module_short"] = _m
