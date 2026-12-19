# 🌱 Parvarish Coach

Evidence-based communication coaching for parents of children and teens (0–18), in **English, Roman Urdu and Urdu**.
Streamlit app · Groq (free models) · FAISS retrieval over WHO / UNICEF / AAP / other recognised sources · optional Serper web fallback.

> General parenting guidance only. Not medical or psychological advice.

## How it works
1. A **rule-based safety layer** (`core/safety.py`) checks every message first. Self-harm, abuse, child-safety, diet/weight-loss and medicine/diagnosis questions get a fixed reply and never reach the model.
2. **Sources:** passages come from your FAISS index (`core/retrieval.py`, filtered by age band) and/or **live trusted-site search and page fetching** (`core/web.py`, see below).
3. **Groq** (`core/llm.py`) writes the answer only from those passages, with citations. If the primary model hits a limit, it falls back to the second model.
4. Per-session and daily request limits plus an answer cache protect the free tier.

## Setup (local or GitHub Codespaces)
```bash
pip install -r requirements.txt
cp .streamlit/secrets.toml.example .streamlit/secrets.toml   # then add your keys
```

## Interface
- Gradient hero banner, always-visible disclaimer, and a settings card with age pills, module pills and a language selector (works on phones without opening the sidebar).
- Clickable starter questions in the chosen language (hidden after the first message), step-by-step progress ("Searching trusted sources…", "Writing your answer…"), animated answers, a Sources panel, thumbs feedback, "Save answer" download and a "New conversation" button.
- Urdu messages switch to right-to-left, including numbered lists.
- Colours and fonts: `.streamlit/config.toml` (theme) and `core/ui_style.py` (CSS). Change the palette there.

## Live mode: search and fetch trusted websites
With `SERPER_API_KEY` set, the app can work **without any FAISS index**:

1. For Urdu or Roman Urdu messages, a small Groq call first rewrites the question as a short English search query.
2. Serper searches only the allowlisted domains (`TRUSTED_DOMAINS` in `core/config.py`: who.int, unicef.org, healthychildren.org, aap.org, cdc.gov, developingchild.harvard.edu, nhs.uk).
3. The top 3 pages (HTML or PDF) are opened live, the most relevant passages are extracted, and the model answers with citations that link to the page.

Safeguards: only https pages on the allowlist are opened (including after redirects), robots.txt is respected, downloads are size-capped, pages are cached in memory for 6 hours, and page text is treated as reference material, never as instructions. If a page cannot be fetched, the search snippet is used instead.

Cost and limits: each English answer uses 1 Serper search and 1 Groq call; each Urdu or Roman Urdu answer uses 2 Groq calls. Watch your Serper credits and `DAILY_BUDGET`.
If you also build an index, the app uses both and a sidebar toggle turns live search on or off.
Edit `USER_AGENT` in `core/config.py` to include a contact URL or email before launch.

## Build the knowledge base (optional)
1. Put PDFs / .txt files in `data/sources/` (only documents whose licence allows reuse; WHO publications are typically CC BY-NC-SA).
2. `cp data/sources.example.json data/sources.json` and describe each file: title, publisher, year, `age_bands` (`"0-2"`, `"3-5"`, `"6-12"`, `"13-18"` or `"all"`).
3. `python scripts/ingest.py` creates `index/faiss.index` and `index/chunks.json`.
4. Commit the two files in `index/` (not the PDFs).

**Bringing your own FAISS files?** They must match this format: same embedding model (`intfloat/multilingual-e5-small`, passages embedded with the `"passage: "` prefix, vectors normalised, inner-product index) and a row-aligned `chunks.json`, a list of objects with `text`, `title`, `publisher`, `year`, `page`, `age_bands`.

## Run
```bash
streamlit run app.py
```

## Deploy on Streamlit Community Cloud
1. Push to GitHub (`.gitignore` already excludes `secrets.toml`).
2. Create the app from the repo, main file `app.py`.
3. App settings → Secrets: paste the contents of `.streamlit/secrets.toml.example` with your real keys.

## Before public launch
- [ ] Confirm Groq model names and free-tier limits on console.groq.com (limits change often) and set `DAILY_BUDGET` below your daily request limit.
- [ ] Add **verified** helplines (`HELPLINES` in `core/config.py` or in Secrets).
- [ ] Have a pediatrician or child psychologist review `core/safety.py` and `core/prompts.py`, and have native speakers review the Urdu and Roman Urdu text in `core/lang.py` and `core/safety.py`.
- [ ] Test with 10–15 parents; check the thumbs up/down log in `feedback.csv` (ratings only, no conversation text).

## Tests
`python tests/test_core.py` and `python tests/test_web.py`
