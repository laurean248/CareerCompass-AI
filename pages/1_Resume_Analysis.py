import os
import pandas as pd
import plotly.express as px
import streamlit as st
from database import list_resumes, save_resume
from modules.proficiency import estimate_proficiency
from modules.resume_parser import parse_resume
from modules.state import ensure_loaded, set_resume

st.set_page_config(page_title="Resume Analysis", page_icon="📄", layout="wide")
st.title("📄 Resume Analysis")

ensure_loaded()

UPLOAD_DIR = os.path.join("uploads", "resumes")
os.makedirs(UPLOAD_DIR, exist_ok=True)

# Saved resumes
saved = list_resumes()
if saved:
    labels = {r["id"]: f"{r['filename']} ({r['created_at']:%d %b %H:%M})" for r in saved}
    c1, c2 = st.columns([3, 1])
    pick = c1.selectbox("Saved resumes", list(labels), format_func=lambda i: labels[i])
    c2.button("Load resume", on_click=set_resume, args=(pick,))

# Upload a new one
uploaded = st.file_uploader("Upload a resume", type=["pdf", "docx"])
if uploaded:
    data = uploaded.getvalue()
    upload_key = (uploaded.name, len(data))
    if st.session_state.get("last_upload") != upload_key:
        path = os.path.join(UPLOAD_DIR, uploaded.name)
        with open(path, "wb") as f:
            f.write(data)
        try:
            text = parse_resume(uploaded.name, data)
        except Exception as e:
            st.error(f"Could not read this file: {e}")
            st.stop()
        if not text:
            st.warning("No text found. This may be a scanned PDF (image only).")
        else:
            skills = estimate_proficiency(text)
            rid = save_resume(uploaded.name, path, text, skills)
            st.session_state.update(
                resume_id=rid, resume_name=uploaded.name,
                resume_text=text, resume_skills=skills,
                last_upload=upload_key,
            )
            for k in ("learning_plan", "skill_gaps", "roadmap"):
                st.session_state.pop(k, None)

# Show whichever resume is active
text = st.session_state.get("resume_text")
skills = st.session_state.get("resume_skills")
if text:
    st.success(
        f"Active resume: {st.session_state.get('resume_name', '')} "
        f"({len(text.split())} words)"
    )
    with st.expander("Extracted text"):
        st.text_area("Text", text, height=300, label_visibility="collapsed")

    st.subheader(f"Skills found: {len(skills or [])}")
    if skills:
        df_skills = pd.DataFrame(skills)
        st.dataframe(df_skills, width="stretch")
        fig = px.bar(df_skills, x="level", y="skill", color="category",
                     orientation="h", range_x=[0, 5],
                     title="Estimated proficiency (0-5)")
        fig.update_layout(yaxis={"categoryorder": "total ascending"})
        st.plotly_chart(fig, width="stretch")
    else:
        st.info("No known skills detected. Try adding more skills to data/skills.csv.")
else:
    st.info("Upload a resume to get started.")