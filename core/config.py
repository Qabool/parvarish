"""Central settings. Secrets come from Streamlit Secrets (or environment variables locally)."""
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
INDEX_DIR = ROOT / "index"

# Multilingual embedding model: handles English, Urdu and Roman Urdu queries against English documents.
# IMPORTANT: the same model must be used to build the index and to search it.
EMBED_MODEL = "intfloat/multilingual-e5-small"

AGE_BANDS = ["0-2", "3-5", "6-12", "13-18"]
TOP_K = 4                 # passages sent to the model (keep small: free-tier token limits are tight)
MAX_CHUNK_CHARS = 1000
HISTORY_TURNS = 2         # previous exchanges sent to the model
MAX_OUTPUT_TOKENS = 1400  # gpt-oss models spend some of this on reasoning

SESSION_LIMIT_PER_HOUR = 15   # per visitor session
DAILY_BUDGET = 800            # shared across all visitors; keep below your Groq free-tier requests/day

# Used only when the "search trusted websites" option is on and a Serper key exists.
TRUSTED_DOMAINS = [
    # AAP / HealthyChildren.org are left out on purpose: their terms restrict AI use. Add them only with written permission.
    "who.int", "unicef.org", "cdc.gov", "nhs.uk",
]

# Add VERIFIED helplines here (or in secrets as HELPLINES). Shown under safety messages.
# Example: {"Emergency": "1122"}  <-- confirm every number before launch.
HELPLINES = {}


def secret(name, default=None):
    try:
        import streamlit as st
        if name in st.secrets:
            return st.secrets[name]
    except Exception:
        pass
    return os.environ.get(name, default)

# ---- Live web mode ----
USER_AGENT = "ParvarishCoachBot/0.1 (educational parenting app)"
LIVE_PAGES = 3      # how many trusted result pages to open per question
LIVE_PASSAGES = 4   # passages sent to the model
