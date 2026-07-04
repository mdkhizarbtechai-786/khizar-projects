# Scanline — AI Resume Analyzer

Flask app that parses an uploaded resume (PDF/DOCX), compares it against a
pasted job description, and returns an ATS-style match score, keyword
gap analysis, and role recommendations.

## Quick start

```bash
python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
pip install -r requirements.txt
python app.py
```

Open **http://127.0.0.1:5000**. A `resume_analyzer.db` SQLite file is
created automatically on first run — no database setup required.

## How it works

- **`resume_parser.py`** — extracts raw text from PDF (`pdfplumber`) or
  DOCX (`python-docx`), then pulls out email/phone (regex), skills
  (keyword match against `skills_data.py`), education, and years of
  experience.
- **`ats_engine.py`** — blends two signals into the final 0–100 score:
  keyword/skill overlap between resume and job description (65%), and
  TF-IDF cosine similarity of the full texts (35%, via scikit-learn).
  Also does simple role-fit scoring against a small set of role profiles.
- **`database.py`** — SQLite persistence layer. Every scan is saved so
  you get a history on the homepage.
- **`app.py`** — routes: `/` (upload form), `/analyze` (POST, runs the
  pipeline), `/result/<id>` (scan report).

No spaCy/NLTK dependency — the NLP here is regex + curated keyword lists
plus TF-IDF, which keeps the app installable anywhere without large
model downloads, while still giving genuinely useful ATS-style output.

## Migrating from SQLite to MySQL

The schema in `database.py` is written in portable SQL. To move to MySQL:

1. `pip install pymysql`
2. Swap `get_db()` in `database.py` to open a `pymysql` connection
   instead of `sqlite3.connect(...)`.
3. Use the MySQL schema already included as a comment in
   `database.py` (`AUTO_INCREMENT`, `JSON`, `LONGTEXT` types).
4. Everything else — `save_analysis`, `get_analysis`,
   `get_recent_analyses` — stays the same since they only use
   standard parameterized SQL.

## Extending

- Add more terms to `SKILLS_DB` in `skills_data.py` to widen keyword
  detection.
- Add more entries to `ROLE_PROFILES` in `ats_engine.py` for more job
  role recommendations.
- Swap the keyword/similarity weighting in `ats_engine.py`
  (`KEYWORD_WEIGHT` / `SIMILARITY_WEIGHT`) to tune scoring behavior.

## Notes

- Max upload size is 5 MB; only `.pdf` and `.docx` are accepted.
- Uploaded files are deleted immediately after parsing — only the
  extracted text/data is stored in the database.
- This is a local dev build (`debug=True`). Turn that off and set a
  real `SECRET_KEY` env var before deploying anywhere public.
