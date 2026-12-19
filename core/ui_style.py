"""Visual design: palette, hero banner, cards, chat bubbles, buttons and mobile tweaks."""

CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Nunito:wght@400;600;700;800&family=Noto+Naskh+Arabic:wght@400;600;700&display=swap');
:root{--navy:#1F3A5F;--teal:#1F7A6D;--mint:#E6F2EF;--sand:#FFF6E8;--amber:#F2A65A;--ink:#1B2B34;--line:#DCE8E5;}

.stApp, .stApp p, .stApp li, .stApp label, .stApp button, .stApp textarea, .stApp input{
  font-family:'Nunito', system-ui, 'Noto Naskh Arabic', sans-serif;}
.stApp{background:linear-gradient(180deg,#F6F9F8 0%,#EAF3F0 100%);color:var(--ink);}
.block-container{padding-top:1.1rem;padding-bottom:6rem;max-width:820px;}
header[data-testid="stHeader"]{background:transparent;}
#MainMenu, footer{visibility:hidden;}

/* ---------- hero ---------- */
.hero{position:relative;overflow:hidden;border-radius:22px;padding:26px 28px 24px;color:#fff;margin-bottom:14px;
  background:linear-gradient(135deg,#1F3A5F 0%,#1F7A6D 100%);box-shadow:0 10px 30px rgba(31,58,95,.25);}
.hero:before{content:"";position:absolute;right:-60px;top:-70px;width:210px;height:210px;border-radius:50%;background:rgba(255,255,255,.08);}
.hero:after{content:"";position:absolute;right:70px;bottom:-90px;width:170px;height:170px;border-radius:50%;background:rgba(242,166,90,.28);}
.hero .badges{display:flex;gap:8px;flex-wrap:wrap;margin-bottom:8px;position:relative;z-index:1;}
.hero .badge{background:rgba(255,255,255,.16);border:1px solid rgba(255,255,255,.3);padding:3px 11px;border-radius:999px;font-size:.78rem;font-weight:700;}
.hero h1{margin:4px 0 6px !important;padding:0 !important;font-size:2.15rem !important;font-weight:800 !important;color:#fff !important;position:relative;z-index:1;unicode-bidi:plaintext;text-align:start;}
.hero p{margin:0 !important;font-size:1.02rem;color:#fff !important;opacity:.93;max-width:88%;position:relative;z-index:1;unicode-bidi:plaintext;text-align:start;}

.note{background:var(--sand);border:1px solid #F3DDBB;border-left:5px solid var(--amber);border-radius:12px;padding:10px 14px;
  font-size:.88rem;color:#5b4a2b;margin-bottom:14px;unicode-bidi:plaintext;text-align:start;}

/* ---------- cards ---------- */
[data-testid="stVerticalBlockBorderWrapper"]{background:#fff;border:1px solid var(--line) !important;border-radius:18px !important;
  box-shadow:0 4px 18px rgba(31,58,95,.07);}
[data-testid="stAlert"]{border-radius:14px;}
[data-testid="stStatus"]{border-radius:14px;}
button[kind="pills"], button[kind="pillsActive"], button[kind="segmented_control"], button[kind="segmented_controlActive"]{border-radius:999px !important;font-weight:700;}

/* ---------- chat ---------- */
[data-testid="stChatMessage"]{background:#fff;border:1px solid var(--line);border-radius:18px;padding:14px 16px;margin-bottom:10px;
  box-shadow:0 2px 10px rgba(31,58,95,.05);animation:fadeUp .35s ease both;}
[data-testid="stChatMessage"]:has([data-testid="stChatMessageAvatarUser"]),
[data-testid="stChatMessage"]:has([data-testid="chatAvatarIcon-user"]){background:var(--mint);border-color:#CFE5DF;}
[data-testid="stChatMessage"] p, [data-testid="stChatMessage"] li, [data-testid="stChatInput"] textarea{
  unicode-bidi:plaintext;text-align:start;line-height:1.85;}
[data-testid="stChatInput"]{border-radius:16px;border:1px solid var(--line);box-shadow:0 4px 18px rgba(31,58,95,.08);}
/* Urdu messages: force right-to-left for paragraphs AND list markers */
.rtl-flag{display:block;height:0;}
[data-testid="stChatMessage"]:has(.rtl-flag) [data-testid="stMarkdownContainer"],
[data-testid="stChatMessage"]:has(.rtl-flag) ol, [data-testid="stChatMessage"]:has(.rtl-flag) ul{direction:rtl;text-align:right;padding-inline-start:1.6em;}
.chip{display:inline-block;background:var(--mint);color:var(--teal);border:1px solid #CFE5DF;border-radius:999px;
  padding:2px 11px;font-size:.78rem;font-weight:700;margin-bottom:6px;}
@keyframes fadeUp{from{opacity:0;transform:translateY(8px);}to{opacity:1;transform:none;}}

/* ---------- buttons (starter cards, new chat, download) ---------- */
.stButton, .stDownloadButton, [data-testid="stButton"], [data-testid="stDownloadButton"], [class*="st-key-starter_"]{width:100% !important;}
.stButton>button, .stDownloadButton>button{width:100%;border-radius:14px;border:1px solid var(--line);background:#fff;color:var(--ink);
  font-weight:700;padding:.6rem .9rem;transition:all .18s ease;}
.stButton>button:hover, .stDownloadButton>button:hover{border-color:var(--teal);color:var(--teal);transform:translateY(-2px);
  box-shadow:0 6px 16px rgba(31,122,109,.16);}
[class*="st-key-starter_"] button{justify-content:flex-start !important;text-align:start !important;min-height:3.1rem;animation:fadeUp .4s ease both;}
[class*="st-key-starter_"] button p, [class*="st-key-starter_"] button div{text-align:start !important;width:100%;unicode-bidi:plaintext;}
.starters-title{font-weight:800;color:var(--navy);margin:8px 0 8px;font-size:1.02rem;unicode-bidi:plaintext;text-align:start;}

/* ---------- sidebar ---------- */
[data-testid="stSidebar"]{background:linear-gradient(180deg,#E9F3F0,#F6F9F8);border-right:1px solid var(--line);}

@media (max-width:640px){
  .hero{padding:20px 18px;}
  .hero h1{font-size:1.65rem !important;}
  .hero p{max-width:100%;}
  .block-container{padding-left:.8rem;padding-right:.8rem;}
}
</style>
"""
