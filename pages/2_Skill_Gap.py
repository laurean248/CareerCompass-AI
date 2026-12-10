import pandas as pd
import streamlit as st
from modules.job_analyzer import analyze_job

st.set_page_config(page_title="Skill Gap", page_icon="🎯", layout="wide")
st.title("🎯 Skill Gap Analysis")

job_title = st.text_input("Target role", placeholder="e.g. Data Analyst")
jd_text = st.text_area("Paste the job description", height=300)

if st.button("Analyze job"):
    if not jd_text.strip():
        st.warning("Please paste a job description first.")
    else:
        st.session_state["job_title"] = job_title
        st.session_state["job_skills"] = analyze_job(jd_text)

job_skills = st.session_state.get("job_skills")

if job_skills:
    st.subheader(f"Skills required for {st.session_state.get('job_title') or 'this role'}")
    st.dataframe(pd.DataFrame(job_skills), width="stretch")

    resume_skills = st.session_state.get("resume_skills")
    if resume_skills:
        have = {s["skill"] for s in resume_skills}
        need = {s["skill"] for s in job_skills}
        st.subheader("Quick comparison (exact match only)")
        c1, c2 = st.columns(2)
        c1.success("You have: " + (", ".join(sorted(need & have)) or "none"))
        c2.error("Missing: " + (", ".join(sorted(need - have)) or "none"))
    else:
        st.info("Upload your resume on the Resume Analysis page to see the comparison.")
elif job_skills is not None:
    st.info("No known skills found. Add more skills to data/skills.csv.")