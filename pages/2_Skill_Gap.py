import pandas as pd
import plotly.express as px
import streamlit as st
from database import list_jobs, save_job
from modules.gap_detector import detect_gaps
from modules.job_analyzer import analyze_job
from modules.learning_order import order_gaps
from modules.state import ensure_loaded, set_job

st.set_page_config(page_title="Skill Gap", page_icon="🎯", layout="wide")
st.title("🎯 Skill Gap Analysis")

ensure_loaded()

# Saved jobs
saved = list_jobs()
if saved:
    labels = {j["id"]: f"{j['title'] or 'Untitled'} ({j['created_at']:%d %b %H:%M})" for j in saved}
    c1, c2 = st.columns([3, 1])
    pick = c1.selectbox("Saved jobs", list(labels), format_func=lambda i: labels[i])
    c2.button("Load job", on_click=set_job, args=(pick,))

job_title = st.text_input(
    "Target role", value=st.session_state.get("job_title", ""),
    placeholder="e.g. Data Analyst",
)
jd_text = st.text_area(
    "Paste the job description", value=st.session_state.get("jd_text_saved", ""),
    height=300,
)

if st.button("Analyze job"):
    if not jd_text.strip():
        st.warning("Please paste a job description first.")
    else:
        skills_found = analyze_job(jd_text)
        job_id = save_job(job_title, jd_text, skills_found)
        set_job(job_id)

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

        total_needed = sum(r["needed_level"] for r in results)
        total_have = sum(min(r["your_level"], r["needed_level"]) for r in results)
        overall = round(100 * total_have / total_needed) if total_needed else 0
        st.metric("Overall match", f"{overall}%")

        gaps = detect_gaps(results)
        st.session_state["skill_gaps"] = gaps

        st.subheader("Your skill gaps (highest priority first)")
        if gaps:
            st.dataframe(pd.DataFrame(gaps), width="stretch")

            fig = px.bar(
                pd.DataFrame(gaps),
                x="priority_score", y="skill", color="priority",
                orientation="h",
                color_discrete_map={"High": "#e74c3c", "Medium": "#f39c12", "Low": "#2ecc71"},
                title="Skill gaps by priority",
            )
            fig.update_layout(yaxis={"categoryorder": "total ascending"})
            st.plotly_chart(fig, width="stretch")

            plan = order_gaps(gaps, resume_skills)
            st.session_state["learning_plan"] = plan

            st.subheader("Suggested learning order")
            st.dataframe(
                pd.DataFrame(plan)[["step", "skill", "importance", "priority", "note"]],
                width="stretch",
            )

            st.divider()
            st.success("Plan ready. Open **Learning Roadmap** in the sidebar to generate your roadmap.")
        else:
            st.session_state["learning_plan"] = []
            st.success("No gaps found. Your resume covers this role.")
    else:
        st.info("Upload your resume on the Resume Analysis page to see the comparison.")
elif job_skills is not None:
    st.info("No known skills found. Add more skills to data/skills.csv.")