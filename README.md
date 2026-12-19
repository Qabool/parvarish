# 🌱 Parvarish Coach

Evidence-based communication coaching for parents of children and teens (0–18), in **English, Roman Urdu and Urdu**.
Streamlit app · Groq (free models) · FAISS retrieval over WHO / UNICEF / AAP / other recognised sources · optional Serper web fallback.

> General parenting guidance only. Not medical or psychological advice.

## How it works
1. A **rule-based safety layer** (`core/safety.py`) checks every message first. Self-harm, abuse, child-safety, diet/weight-loss and medicine/diagnosis questions get a fixed reply and never reach the model.
2. **Retrieval** (`core/retrieval.py`) finds the best passages from your FAISS index, filtered by the child's age band.
3. **Groq** (`core/llm.py`) writes the answer only from those passages, with citations. If the primary model hits a limit, it falls back to the second model.
4. Per-session and daily request limits plus an answer cache protect the free tier.

## Setup (local or GitHub Codespaces)
```bash
pip install -r requirements.txt
cp .streamlit/secrets.toml.example .streamlit/secrets.toml   # then add your keys
```

## Build the knowledge base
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
`python tests/test_core.py`
