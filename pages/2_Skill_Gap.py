import pandas as pd
import streamlit as st
import plotly.express as px
from modules.gap_detector import detect_gaps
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
        from modules.skill_matcher import match_skills
        results = match_skills(resume_skills, job_skills)
        st.subheader("Skill match results")
        st.dataframe(pd.DataFrame(results), width="stretch")

        total = len(results)
        score = sum(1.0 if r["status"] == "Matched" else 0.5 if r["status"] == "Partial" else 0
                    for r in results)
        st.metric("Overall match", f"{round(100 * score / total)}%")
    
        gaps = detect_gaps(results)
        st.session_state["skill_gaps"] = gaps

        st.subheader("Your skill gaps (highest priority first)")
        if gaps:
            st.dataframe(pd.DataFrame(gaps), width="stretch")
        else:
            st.success("No gaps found. Your resume covers this role.")

        if gaps:
            fig = px.bar(
                pd.DataFrame(gaps),
                x="priority_score", y="skill", color="priority",
                orientation="h",
                color_discrete_map={"High": "#e74c3c", "Medium": "#f39c12", "Low": "#2ecc71"},
                title="Skill gaps by priority",
            )
            fig.update_layout(yaxis={"categoryorder": "total ascending"})
            st.plotly_chart(fig, use_container_width=True)
    else:
        st.info("Upload your resume on the Resume Analysis page to see the comparison.")
elif job_skills is not None:
    st.info("No known skills found. Add more skills to data/skills.csv.")