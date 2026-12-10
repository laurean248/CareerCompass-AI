import os
import streamlit as st
from modules.skill_extractor import extract_skills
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
        

        skills = extract_skills(text)
        st.session_state["resume_skills"] = skills

        st.subheader(f"Skills found: {len(skills)}")
        if skills:
            st.dataframe(pd.DataFrame(skills), use_container_width=True)
        else:
            st.info("No known skills detected. Try adding more skills to datasets/skills.csv.")