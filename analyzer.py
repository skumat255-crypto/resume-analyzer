"""Text extraction and transparent resume matching helpers."""

from __future__ import annotations

import io
import os
import re
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from collections import Counter
from typing import Iterable

import nltk
from nltk.corpus import stopwords
from nltk.tokenize import word_tokenize

try:
    import spacy
except ImportError:  # pragma: no cover - optional fallback
    spacy = None

SKILL_GROUPS = {
    "Python": ["python"], "SQL": ["sql", "mysql", "postgresql", "postgres", "sqlite"],
    "Data analysis": ["data analysis", "data analytics", "pandas", "numpy", "data visualization"],
    "Machine learning": ["machine learning", "scikit-learn", "tensorflow", "pytorch", "deep learning"],
    "NLP": ["nlp", "natural language processing", "spacy", "nltk", "text mining"],
    "Power BI": ["power bi", "powerbi"], "Tableau": ["tableau"],
    "Excel": ["excel", "spreadsheets", "pivot tables"], "AWS": ["aws", "amazon web services"],
    "Azure": ["azure"], "GCP": ["gcp", "google cloud"], "Docker": ["docker", "kubernetes"],
    "Git": ["git", "github", "gitlab"], "Java": ["java"], "JavaScript": ["javascript", "typescript"],
    "React": ["react", "react.js"], "HTML/CSS": ["html", "css"],
    "Project management": ["project management", "agile", "scrum", "kanban"],
    "Communication": ["communication", "stakeholder management", "presentation"],
    "Leadership": ["leadership", "team lead", "people management"],
    "SQL databases": ["database design", "data modeling", "database"],
    "APIs": ["api", "rest api", "graphql"], "ETL": ["etl", "data pipeline", "data engineering"],
    "Statistics": ["statistics", "statistical analysis", "hypothesis testing"],
}

ROLE_PROFILES = {
    "Data Analyst": {"sql", "data analysis", "excel", "tableau", "power bi", "statistics", "python"},
    "Data Scientist": {"python", "machine learning", "statistics", "sql", "data analysis", "nlp"},
    "Machine Learning Engineer": {"python", "machine learning", "docker", "aws", "api", "tensorflow", "pytorch"},
    "Backend Developer": {"python", "java", "sql", "api", "git", "docker"},
    "Frontend Developer": {"javascript", "react", "html/css", "git", "api"},
    "Project Manager": {"project management", "communication", "leadership", "agile", "scrum"},
    "Business Intelligence Analyst": {"sql", "power bi", "tableau", "data analysis", "excel", "communication"},
}

COURSES = {
    "Python": "Python practice: complete a small automation or data project and publish a clear README.",
    "SQL": "SQL practice: work through joins, window functions, and query optimization using a sample database.",
    "Data analysis": "Data analysis: build a portfolio project that includes a question, method, chart, and conclusion.",
    "Machine learning": "Machine learning: study model evaluation and build a reproducible end-to-end project.",
    "NLP": "NLP: explore text preprocessing, embeddings, and evaluation with a small text classification project.",
    "Power BI": "Power BI: create a dashboard with a documented data model and interactive filters.",
    "Tableau": "Tableau: build a dashboard and explain the decisions each visualization supports.",
    "AWS": "AWS: review cloud fundamentals and deploy a small project using managed services.",
    "Docker": "Docker: containerize a small app and document how to build and run it.",
    "Statistics": "Statistics: practice interpreting confidence intervals, experiments, and common sources of bias.",
}


def extract_text(filename: str, data: bytes) -> str:
    """Extract text from supported files; reject unsupported or empty content."""
    name = filename.lower()
    if name.endswith(".pdf"):
        from pypdf import PdfReader
        reader = PdfReader(io.BytesIO(data))
        text = "\n".join(page.extract_text() or "" for page in reader.pages)
    elif name.endswith(".docx"):
        from docx import Document
        doc = Document(io.BytesIO(data))
        text = "\n".join(p.text for p in doc.paragraphs)
        for table in doc.tables:
            text += "\n" + "\n".join(" ".join(cell.text for cell in row.cells) for row in table.rows)
    else:
        raise ValueError("Only PDF and DOCX files are supported.")
    return re.sub(r"\s+", " ", text).strip()


def pyresparser_profile(filename: str, data: bytes) -> dict:
    """Try PyResParser's resume profile extraction; safely fall back if unavailable."""
    try:
        from pyresparser import ResumeParser
        suffix = ".pdf" if filename.lower().endswith(".pdf") else ".docx"
        with tempfile.NamedTemporaryFile(suffix=suffix) as temp:
            temp.write(data)
            temp.flush()
            result = ResumeParser(temp.name).get_extracted_data() or {}
        return {key: result.get(key) for key in ("name", "email", "mobile_number", "no_of_pages", "skills", "degree") if result.get(key)}
    except Exception:
        # PyResParser may need a separately installed spaCy model and has strict
        # legacy dependency constraints; the app still works with local parsing.
        return {}


def _tokens(text: str) -> list[str]:
    try:
        words = word_tokenize(text.lower())
    except LookupError:
        words = re.findall(r"[a-zA-Z][a-zA-Z+#.\-/]*", text.lower())
    try:
        stops = set(stopwords.words("english"))
    except LookupError:
        stops = {"the", "and", "for", "with", "from", "this", "that", "you", "your", "are", "was", "will", "our", "their", "have", "has", "job", "role"}
    return [w for w in words if len(w) > 2 and w not in stops]


def _skills(text: str) -> set[str]:
    lower = text.lower()
    found = set()
    for canonical, terms in SKILL_GROUPS.items():
        if any(re.search(r"(?<![\w+#])" + re.escape(term) + r"(?![\w+#])", lower) for term in terms):
            found.add(canonical)
    return found


def _keywords(text: str, limit: int = 12) -> list[tuple[str, int]]:
    tokens = _tokens(text)
    common = {"experience", "work", "team", "skills", "ability", "including", "required", "preferred", "years", "strong", "using", "knowledge"}
    counts = Counter(t for t in tokens if t not in common and not t.isdigit())
    return counts.most_common(limit)


def _resume_tips(text: str, word_count: int) -> list[str]:
    tips = []
    if word_count < 250:
        tips.append("Your resume text is quite short. Add relevant projects, responsibilities, and outcomes if they are missing.")
    elif word_count > 1100:
        tips.append("Your resume is lengthy. Consider prioritizing recent, role-relevant details and removing repetition.")
    if not re.search(r"\b\d+(?:\.\d+)?\s*(?:%|users|customers|hours|days|weeks|months|years|\$|k|m)\b", text, re.I):
        tips.append("Add measurable outcomes where accurate, such as time saved, revenue, scale, or quality improvements.")
    if not re.search(r"\b(?:linkedin\.com|github\.com|portfolio|website)\b", text, re.I):
        tips.append("Consider including a professional profile or portfolio link if it supports your application.")
    if not re.search(r"\b(?:education|bachelor|master|university|college|degree)\b", text, re.I):
        tips.append("Check whether relevant education or training should be included for the target role.")
    if not tips:
        tips.append("Keep tailoring the top summary and most recent experience to the target role, using concrete evidence.")
    return tips[:5]


def _roles(resume_skills: set[str]) -> list[tuple[str, int, str]]:
    scored = []
    for role, profile in ROLE_PROFILES.items():
        overlap = resume_skills & profile
        pct = round(100 * len(overlap) / len(profile))
        if overlap:
            examples = ", ".join(sorted(overlap)[:4])
            scored.append((role, pct, f"Shared profile skills: {examples}."))
    return sorted(scored, key=lambda row: row[1], reverse=True)[:4]


def analyze_resume(resume_text: str, job_text: str = "") -> dict:
    resume_skills = _skills(resume_text)
    job_skills = _skills(job_text)
    matched = sorted(resume_skills & job_skills) if job_text.strip() else sorted(resume_skills)
    missing = sorted(job_skills - resume_skills)
    denominator = len(job_skills) if job_skills else max(1, len(resume_skills))
    match_score = round(100 * len(matched) / denominator) if job_skills else min(100, round(30 + len(resume_skills) * 7))
    word_count = len(_tokens(resume_text))
    years = [int(x) for x in re.findall(r"\b(\d{1,2})\+?\s+years?\b", resume_text.lower())]
    level = "Experienced" if years and max(years) >= 5 else "Early to mid career"
    contact = []
    if re.search(r"[\w.+-]+@[\w.-]+\.[a-zA-Z]{2,}", resume_text): contact.append("email")
    if re.search(r"(?:\+?\d[\d ()-]{7,}\d)", resume_text): contact.append("phone")
    focus_skills = missing[:5] if job_text.strip() else sorted(resume_skills)[:5]
    learning = [COURSES[s] for s in focus_skills if s in COURSES][:5]
    if not learning:
        learning = ["Choose one role-specific skill and build a small, documented project that demonstrates it."]

    # Load spaCy only when a compatible local language model has been installed.
    # spaCy and PyResParser are optional enrichments; the core analyzer remains usable without them.
    entities = []
    if spacy is not None:
        try:
            nlp = spacy.load(os.getenv("SPACY_MODEL", "en_core_web_sm"))
            entities = [ent.text for ent in nlp(resume_text[:50000]).ents if ent.label_ in {"ORG", "PERSON", "GPE"}][:12]
        except (OSError, ValueError):
            pass

    return {
        "match_score": match_score,
        "matched_skills": matched,
        "missing_skills": missing,
        "keywords": _keywords(job_text),
        "roles": _roles(resume_skills) or [("Generalist profile", 0, "Add more specific project and skill details to improve role suggestions.")],
        "learning": learning,
        "tips": _resume_tips(resume_text, word_count),
        "word_count": word_count,
        "experience_level": level,
        "contact_fields": contact,
        "entities": entities,
        "created_at": datetime.now(timezone.utc).isoformat(),
    }
