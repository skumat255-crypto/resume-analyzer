"""Resume and job description analyzer built with Streamlit."""

from __future__ import annotations

import io
import os
import re
from collections import Counter
from datetime import datetime, timezone
from typing import Any

import pandas as pd
import plotly.express as px
import streamlit as st

from analyzer import analyze_resume, extract_text, pyresparser_profile
from storage import save_analysis


st.set_page_config(page_title="Resume Lens", page_icon="◈", layout="wide")

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=DM+Mono:wght@400;500&family=DM+Sans:wght@400;500;600;700&display=swap');
:root { --ink:#17241f; --muted:#738079; --paper:#f4f5f0; --green:#b8ef73; --line:#dce2da; }
html, body, [class*="css"] { font-family:'DM Sans',sans-serif; color:var(--ink); }
.stApp { background:var(--paper); }
.block-container { max-width:1240px; padding-top:2.5rem; }
.eyebrow { font:500 11px 'DM Mono',monospace; letter-spacing:.13em; text-transform:uppercase; color:#647168; }
.hero-title { font-size:clamp(38px,5vw,64px); font-weight:600; letter-spacing:-.055em; line-height:1.02; margin:12px 0; }
.hero-copy { color:#647168; font-size:16px; max-width:600px; }
.metric-card,.panel { background:#fff; border:1px solid var(--line); border-radius:14px; padding:22px; }
.metric-label { color:var(--muted); font:500 11px 'DM Mono',monospace; text-transform:uppercase; letter-spacing:.08em; }
.metric-value { font-size:34px; font-weight:600; letter-spacing:-.04em; margin-top:8px; }
.small-note { font-size:12px; color:var(--muted); }
div[data-testid="stFileUploader"] section { background:#fff; border:1px dashed #aab5aa; border-radius:12px; }
div.stButton > button[kind="primary"] { background:#17241f; color:white; border:0; border-radius:9px; padding:.65rem 1.2rem; }
hr { border-color:var(--line); }
</style>
""", unsafe_allow_html=True)

st.markdown('<div class="eyebrow">Career tools / 01</div>', unsafe_allow_html=True)
st.markdown('<div class="hero-title">A clearer read<br>on your next role.</div>', unsafe_allow_html=True)
st.markdown('<div class="hero-copy">Compare your resume with a job description. Find the skills you show, the ones to strengthen, and practical ways to improve your application.</div>', unsafe_allow_html=True)
st.write("")

with st.sidebar:
    st.markdown("### Resume Lens")
    st.caption("Private by design. Files are analyzed in memory and are not retained. Saving to MySQL is optional.")
    st.markdown("---")
    st.markdown("**How it works**")
    st.caption("Text extraction → NLP cleanup → skill and keyword comparison → actionable report")
    st.markdown("---")
    st.caption("This tool offers career guidance, not hiring decisions. Review recommendations for accuracy.")

left, right = st.columns([1, 1], gap="large")
with left:
    st.markdown('<div class="eyebrow">01 / Your resume</div>', unsafe_allow_html=True)
    resume_file = st.file_uploader("Upload a PDF or Word document", type=["pdf", "docx"], label_visibility="collapsed")
    st.markdown('<div class="small-note">PDF and DOCX · up to 10 MB</div>', unsafe_allow_html=True)
with right:
    st.markdown('<div class="eyebrow">02 / Target role</div>', unsafe_allow_html=True)
    job_text = st.text_area("Paste job description", height=160, placeholder="Paste the role description here for a tailored analysis…", label_visibility="collapsed")

with st.expander("Or analyze resume without a job description"):
    st.caption("Role suggestions and general resume feedback will be based on your resume alone.")

run = st.button("Analyze resume  →", type="primary", disabled=resume_file is None, use_container_width=False)
if resume_file is not None and resume_file.size > 10 * 1024 * 1024:
    st.error("This file is larger than 10 MB. Please upload a smaller document.")
elif run:
    try:
        resume_text = extract_text(resume_file.name, resume_file.getvalue())
        if len(resume_text.strip()) < 80:
            st.error("I couldn't extract enough text. If this is a scanned PDF, run OCR on it and upload the searchable version.")
            st.stop()
        report = analyze_resume(resume_text, job_text)
        report["parsed_profile"] = pyresparser_profile(resume_file.name, resume_file.getvalue())
    except Exception as exc:
        st.error(f"Couldn't analyze this file: {exc}")
        st.stop()

    st.session_state["resume_report"] = report
    st.session_state["resume_text"] = resume_text
    st.session_state["job_text"] = job_text

report = st.session_state.get("resume_report")
if report:
    st.write("")
    st.markdown("---")
    st.markdown('<div class="eyebrow">Your analysis</div>', unsafe_allow_html=True)
    st.subheader("A practical snapshot of your fit")
    metrics = st.columns(4)
    metric_data = [
        ("MATCH SCORE", f"{report['match_score']}%", "Based on listed skills and keywords"),
        ("SKILLS FOUND", str(len(report["matched_skills"])), "From the resume text"),
        ("SKILLS TO ADD", str(len(report["missing_skills"])), "Mention only if accurate"),
        ("RESUME LENGTH", f"{report['word_count']:,} words", "Extracted text estimate"),
    ]
    for col, (label, value, note) in zip(metrics, metric_data):
        with col:
            st.markdown(f'<div class="metric-card"><div class="metric-label">{label}</div><div class="metric-value">{value}</div><div class="small-note">{note}</div></div>', unsafe_allow_html=True)

    overview, skills_tab, roles_tab, advice_tab = st.tabs(["Overview", "Skills & keywords", "Role ideas", "Improve your resume"])
    with overview:
        c1, c2 = st.columns([1, 1], gap="large")
        with c1:
            st.markdown("#### Skill coverage")
            chart_df = pd.DataFrame({"Group": ["Matched", "To strengthen"], "Skills": [len(report["matched_skills"]), len(report["missing_skills"])]})
            fig = px.pie(chart_df, names="Group", values="Skills", hole=.72, color="Group", color_discrete_map={"Matched":"#789c56", "To strengthen":"#e9b7a4"})
            fig.update_layout(showlegend=True, margin=dict(t=10,b=10,l=0,r=0), height=250, paper_bgcolor="rgba(0,0,0,0)", font_color="#17241f")
            st.plotly_chart(fig, use_container_width=True)
        with c2:
            st.markdown("#### Suggested focus")
            if report["missing_skills"]:
                for skill in report["missing_skills"][:6]:
                    st.markdown(f"- **{skill}** — add a concrete example if you have relevant experience.")
            else:
                st.success("The listed skills align well. Focus on evidence, outcomes, and role-specific language.")
            st.markdown('<div class="small-note">A missing keyword is a prompt to review your experience, not a claim to add automatically.</div>', unsafe_allow_html=True)
    with skills_tab:
        c1, c2 = st.columns(2)
        with c1:
            st.markdown("#### Skills found")
            st.write(", ".join(report["matched_skills"]) or "No common skills detected yet.")
        with c2:
            st.markdown("#### Skills to consider")
            st.write(", ".join(report["missing_skills"]) or "No notable gaps detected.")
        st.markdown("#### Job description keywords")
        if report["keywords"]:
            kw = pd.DataFrame(report["keywords"], columns=["Keyword", "Count"])
            st.plotly_chart(px.bar(kw, x="Count", y="Keyword", orientation="h", color_discrete_sequence=["#789c56"]).update_layout(height=350, yaxis={"categoryorder":"total ascending"}, margin=dict(t=10,b=10,l=0,r=0)), use_container_width=True)
        else:
            st.info("Add a job description to see role-specific keywords.")
    with roles_tab:
        st.markdown("#### Possible role directions")
        for role, confidence, rationale in report["roles"]:
            st.markdown(f"**{role}** · {confidence}% profile overlap  \\n{rationale}")
        st.caption("These are exploratory suggestions based on text patterns, not a prediction of hiring outcomes.")
        st.markdown("#### Learning suggestions")
        for item in report["learning"]:
            st.markdown(f"- {item}")
        st.caption("Course and certification suggestions are topic ideas; check current offerings and prerequisites before enrolling.")
    with advice_tab:
        st.markdown("#### Resume tips")
        for tip in report["tips"]:
            st.markdown(f"- {tip}")
        st.markdown("#### Profile snapshot")
        st.write(f"**Likely experience level:** {report['experience_level']}")
        st.write(f"**Contact details detected:** {', '.join(report['contact_fields']) or 'None'}")
        parsed = report.get("parsed_profile", {})
        if parsed.get("name"):
            st.write(f"**Name (PyResParser):** {parsed['name']}")
        if parsed.get("degree"):
            degrees = parsed["degree"]
            st.write(f"**Education detected (PyResParser):** {', '.join(map(str, degrees)) if isinstance(degrees, list) else degrees}")
        st.caption("Contact details are detected locally and are not included in the report export.")

    st.write("")
    export = pd.DataFrame({"Section": ["Overall score", "Matched skills", "Skills to strengthen", "Suggested roles", "Resume tips"], "Result": [f"{report['match_score']}%", ", ".join(report['matched_skills']), ", ".join(report['missing_skills']), "; ".join(x[0] for x in report['roles']), "; ".join(report['tips'])]})
    st.download_button("Download summary (CSV)", export.to_csv(index=False).encode("utf-8"), file_name="resume-analysis.csv", mime="text/csv")
    if st.button("Save analysis to MySQL", help="Requires MYSQL_HOST, MYSQL_USER, MYSQL_PASSWORD, and MYSQL_DATABASE environment variables"):
        try:
            save_analysis(report)
            st.success("Summary saved. Resume text and contact details were not stored.")
        except Exception as exc:
            st.error(f"Database save unavailable: {exc}")

