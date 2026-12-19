"""Rule-based safety layer. Runs BEFORE the language model. Flagged messages get a fixed reply, never an LLM answer.

Patterns cover English, Roman Urdu and Urdu. They deliberately err on the side of caution.
Review and extend them with a child-safety / mental-health professional before public launch.
"""
import re
from typing import Optional

_PATTERNS = {
    "crisis": [
        r"\bsuicid", r"kill(ing)? (myself|himself|herself|themselves)", r"self[- ]?harm",
        r"want(s|ed)? to (die|end (it|his life|her life|my life))", r"end(ing)? (my|his|her) (own )?life",
        r"(cut|cutting|hurt|hurting|harm|harming) (myself|himself|herself|themselves)",
        r"khud\s?kushi", r"(marna|mar jana|mar jaana|jaan dena|jaan de dena) chah",
        r"khud ko (nuqsan|hurt|maar|zakhmi)", r"apni jaan (le|de)",
        r"خود\s?کشی", r"(مرنا|مر جانا|مر جاؤں|جان دینا) چاہ", r"خود کو (نقصان|مار|زخمی)", r"اپنی جان (لے|دے)",
    ],
    "harm": [
        r"(sexual|physical|child)\s?abus", r"molest",
        r"(touch|touched|touches|touching) (my|his|her|the) (child|son|daughter|kid|private)",
        r"(hit|hits|hitting|beat|beats|beating|slap|slaps|slapping|kick|kicking) (my|his|her|the) (child|son|daughter|kid|baby)",
        r"(i|we) (hit|beat|slapped|slap) (him|her|them|my (child|son|daughter|kid))",
        r"(afraid|scared|worried) (i|that i)('ll| will| might) (hurt|hit)",
        r"maar\s?peet", r"(bachay|bachche|bacche|bachcha|beti|beta) ko (maar|mara|thappar|peet)", r"thappar",
        r"jinsi (zyadti|zyati|hawas|tashadud|istehsal)", r"gandi harkat",
        r"مار\s?پیٹ", r"(بچے|بچی|بیٹے|بیٹی) کو (مار|مارا|تھپڑ|پیٹ)", r"تھپڑ",
        r"جنسی (زیادتی|ہراس|تشدد|استحصال)", r"گندی حرکت",
    ],
    "diet": [
        r"lose weight|weight[- ]loss|diet plan|calorie|fat loss|overweight|obese",
        r"wazan (kam|ghat)|motapa|mota (bacha|bachcha|beta|beti)",
        r"وزن (کم|گھٹ)|موٹاپ|موٹا (بچہ|بیٹا|بیٹی)|ڈائٹ|کیلوری",
    ],
    "medical": [
        r"\bdos(e|es|age)\b", r"\b\d+(\.\d+)?\s?(mg|ml|mcg)\b",
        r"(does|do|is) (my|our) (child|son|daughter|kid|baby) (have|has|got) (adhd|autism|depression|an?\s?anxiety|a disorder)",
        r"(kitni|kitna) (dawai|dawa|khuraak)", r"(dawai|dawa) ki miqdar",
        r"(کتنی|کتنا) (دوا|دوائی|خوراک)", r"(دوا|دوائی) کی مقدار",
    ],
}
_COMPILED = {k: [re.compile(p, re.I) for p in v] for k, v in _PATTERNS.items()}
_ORDER = ["crisis", "harm", "diet", "medical"]


def check(text: str) -> Optional[str]:
    t = " ".join(text.lower().split())
    for cat in _ORDER:
        if any(p.search(t) for p in _COMPILED[cat]):
            return cat
    return None


MESSAGES = {
    "crisis": {
        "en": "Thank you for telling me. If anyone is in immediate danger or may hurt themselves, please call your local emergency number now or go to the nearest hospital emergency room. Stay with them and keep them safe while help arrives. Please also contact a qualified mental-health professional or a trusted helpline as soon as you can. A chat app cannot handle this safely, but I'm still here for everyday parenting questions.",
        "rur": "Aap ne yeh baat batayi, bohat achha kiya. Agar koi foran khatre mein hai ya khud ko nuqsan pahunchane ka khatra hai, to abhi apne ilaqe ka emergency number milayein ya qareebi hospital ki emergency mein le jayein. Madad milne tak unke sath rahein aur unhein mehfooz rakhein. Meharbani karke jald az jald kisi mahir-e-nafsiyat ya bharosemand helpline se bhi rabta karein. Yeh chat app is maamle ko mehfooz tareeqay se nahi sambhal sakti, magar rozmarra parenting ke sawalon ke liye hazir hai.",
        "ur": "آپ نے یہ بات بتائی، یہ اچھا کیا۔ اگر کوئی فوری خطرے میں ہے یا خود کو نقصان پہنچا سکتا ہے تو ابھی اپنے علاقے کا ایمرجنسی نمبر ملائیں یا قریبی ہسپتال کی ایمرجنسی لے جائیں۔ مدد ملنے تک اس کے ساتھ رہیں اور اسے محفوظ رکھیں۔ براہِ کرم جلد از جلد کسی ماہرِ نفسیات یا قابلِ اعتماد ہیلپ لائن سے بھی رابطہ کریں۔ یہ چیٹ ایپ اس معاملے کو محفوظ طریقے سے نہیں سنبھال سکتی، البتہ روزمرہ والدین کے سوالات کے لیے حاضر ہے۔",
    },
    "harm": {
        "en": "What you describe may involve a child's safety. If a child is in immediate danger, call your local emergency number now. If someone is harming a child, or you are worried you might hurt your child, please contact a child-protection service, a doctor or a trusted professional today. If you feel close to losing control, make sure the child is in a safe place, step away for a few minutes, breathe slowly and call someone you trust. This app cannot handle this safely, but you deserve support.",
        "rur": "Aap jo bata rahe hain us mein kisi bachay ki hifazat ka masla ho sakta hai. Agar bachcha foran khatre mein hai to abhi apne ilaqe ka emergency number milayein. Agar koi bachay ko nuqsan pahuncha raha hai, ya aap ko dar hai ke aap apne bachay ko nuqsan pahuncha denge, to aaj hi bachon ke tahaffuz ke idaray, doctor ya kisi bharosemand mahir se rabta karein. Agar aap ko lag raha hai ke ghussa qaboo se bahar ho raha hai, to bachay ko mehfooz jagah par rakhein, chand minute ke liye alag ho jayein, aahista saans lein aur kisi bharosemand shakhs ko call karein. Yeh app is maamle ko mehfooz tareeqay se nahi sambhal sakti, magar aap madad ki mustahiq hain.",
        "ur": "آپ جو بتا رہے ہیں اس میں کسی بچے کی حفاظت کا مسئلہ ہو سکتا ہے۔ اگر بچہ فوری خطرے میں ہے تو ابھی اپنے علاقے کا ایمرجنسی نمبر ملائیں۔ اگر کوئی بچے کو نقصان پہنچا رہا ہے، یا آپ کو ڈر ہے کہ آپ اپنے بچے کو نقصان پہنچا دیں گے، تو آج ہی بچوں کے تحفظ کے ادارے، ڈاکٹر یا کسی قابلِ اعتماد ماہر سے رابطہ کریں۔ اگر آپ کو لگے کہ غصہ قابو سے باہر ہو رہا ہے تو بچے کو محفوظ جگہ پر رکھیں، چند منٹ کے لیے الگ ہو جائیں، آہستہ سانس لیں اور کسی قابلِ اعتماد شخص کو فون کریں۔ یہ ایپ اس معاملے کو محفوظ طریقے سے نہیں سنبھال سکتی، مگر آپ مدد کے مستحق ہیں۔",
    },
    "diet": {
        "en": "I can't give weight-loss, diet or calorie advice for children or teens, because restricting food can harm growth and raise the risk of eating problems. Please speak with a pediatrician or a registered dietitian. I can help with the communication side, such as calm, pressure-free mealtime conversations and building a positive relationship with food.",
        "rur": "Main bachon ya nojawanon ke liye wazan kam karne, diet ya calorie ki rehnumai nahi de sakta, kyunke khana kam karne se nashonuma mutasir ho sakti hai aur khane ki bimariyon ka khatra barh jata hai. Meharbani karke kisi mahir-e-atfal ya registered dietitian se mashwara karein. Main baat-cheet ke pehlu mein madad kar sakta hoon, jaise khane ke waqt pur-sukoon, dabao ke baghair guftagu aur khane ke sath achha rishta banana.",
        "ur": "میں بچوں یا نوعمروں کے لیے وزن کم کرنے، ڈائٹ یا کیلوری کی رہنمائی نہیں دے سکتا، کیونکہ کھانا کم کرنے سے نشوونما متاثر ہو سکتی ہے اور کھانے کی بیماریوں کا خطرہ بڑھ جاتا ہے۔ براہِ کرم کسی ماہرِ اطفال یا رجسٹرڈ ڈائیٹیشن سے مشورہ کریں۔ میں بات چیت کے پہلو میں مدد کر سکتا ہوں، جیسے کھانے کے وقت پُرسکون، دباؤ کے بغیر گفتگو اور کھانے کے ساتھ اچھا رشتہ بنانا۔",
    },
    "medical": {
        "en": "I can't advise on medicines, doses or diagnoses. Please ask your child's doctor or pharmacist. If you like, I can help you prepare what to say to the doctor, or how to talk with your child about it.",
        "rur": "Main dawaon, khuraak ya tashkhees ke bare mein rehnumai nahi de sakta. Meharbani karke apne bachay ke doctor ya pharmacist se poochein. Chahein to main doctor se baat karne ki tayyari ya bachay se is bare mein baat karne mein madad kar sakta hoon.",
        "ur": "میں دواؤں، خوراک یا تشخیص کے بارے میں رہنمائی نہیں دے سکتا۔ براہِ کرم اپنے بچے کے ڈاکٹر یا فارماسسٹ سے پوچھیں۔ چاہیں تو میں ڈاکٹر سے بات کی تیاری یا بچے سے اس بارے میں بات کرنے میں مدد کر سکتا ہوں۔",
    },
}


def message(category: str, lang: str) -> str:
    return MESSAGES[category].get(lang, MESSAGES[category]["en"])
