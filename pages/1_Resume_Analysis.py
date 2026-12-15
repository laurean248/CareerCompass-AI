import os
import streamlit as st
from modules.proficiency import estimate_proficiency
import plotly.express as px
import pandas as pd
from modules.resume_parser import parse_resume

st.set_page_config(page_title="Resume Analysis", page_icon="📄", layout="wide")
st.title("📄 Resume Analysis")

UPLOAD_DIR = os.path.join("uploads", "resumes")
os.makedirs(UPLOAD_DIR, exist_ok=True)

uploaded = st.file_uploader("Upload your resume", type=["pdf", "docx"])

if uploaded:
    data = uploaded.getvalue()

    with open(os.path.join(UPLOAD_DIR, uploaded.name), "wb") as f:
        f.write(data)

    try:
        text = parse_resume(uploaded.name, data)
    except Exception as e:
        st.error(f"Could not read this file: {e}")
        st.stop()

    if not text:
        st.warning("No text found. This may be a scanned PDF (image only).")
    else:
        st.success(f"Extracted {len(text.split())} words from {uploaded.name}")
        st.session_state["resume_text"] = text
        st.text_area("Extracted text", text, height=400)
        

        skills = estimate_proficiency(text)
        st.session_state["resume_skills"] = skills

        st.subheader(f"Skills found: {len(skills)}")
        if skills:
            df_skills = pd.DataFrame(skills)
            st.dataframe(df_skills, width="stretch")

            fig = px.bar(df_skills, x="level", y="skill", color="category",
                         orientation="h", range_x=[0, 5],
                         title="Estimated proficiency (0-5)")
            fig.update_layout(yaxis={"categoryorder": "total ascending"})
            st.plotly_chart(fig, use_container_width=True)
        else:
            st.info("No known skills detected. Try adding more skills to data/skills.csv.")