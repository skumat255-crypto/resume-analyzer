# Resume Lens

A Streamlit resume analyzer that compares a PDF or DOCX resume with a job description. It reports matched and missing skills, role ideas, learning topics, resume tips, and a simple score.

**Live dashboard:** [Open Resume Lens](https://resume-analyzer-uzkhupjwssubnejwrb5jaa.streamlit.app/)

## Run locally

```bash
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\Scripts\activate
pip install -r requirements.txt
streamlit run app.py
```

Upload a PDF or DOCX, then paste a job description. You can also run a general resume review without one. Scanned PDFs need OCR before upload.

## NLP and analysis

- **PyResParser** attempts to extract profile fields from the uploaded file. Its output is optional because the package relies on older NLP dependencies and may need a compatible spaCy model.
- **spaCy** optionally detects organizations, people, and locations when `en_core_web_sm` is installed. Missing model files do not prevent analysis.
- **NLTK** tokenization and stopword filtering support keyword summaries. The app falls back to basic tokenization if the NLTK data package is not locally available.
- Skill matching uses a transparent built-in skill vocabulary and phrase matching. The score is skill coverage, not a hiring probability or an AI hiring decision.
- **pandas** and **Plotly** generate the report tables and visualizations.

To install the spaCy English model, run:

```bash
python -m spacy download en_core_web_sm
```

## Optional MySQL storage

Set `MYSQL_HOST`, `MYSQL_PORT` (optional), `MYSQL_USER`, `MYSQL_PASSWORD`, and `MYSQL_DATABASE` in the environment, then use **Save analysis to MySQL**. The database stores the score, skill lists, suggested roles, and analysis timestamp. It does not store resume text or contact details. Use a dedicated database user with access only to the target database.

## Privacy and limitations

Files are analyzed in memory and are not saved by the app. PyResParser may extract contact information locally for the profile snapshot; contact values are not included in the CSV or database record. This is an assistive tool: check extracted details and suggestions yourself, and only add resume claims you can support. Skill vocabulary and role profiles are intentionally small and can be extended in `analyzer.py`.

## Push to GitHub

This folder is ready to initialize as a Git repository. Add it to the target repository, then:

```bash
git add .
git commit -m "Build Streamlit resume analyzer"
git push
```

Do not commit `.env` files or real resume documents.
