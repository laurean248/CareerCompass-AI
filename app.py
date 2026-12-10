import streamlit as st
from database import test_connection

st.set_page_config(page_title="CareerCompass AI", page_icon="🧭", layout="wide")

st.title("🧭 CareerCompass AI")
st.subheader("Your AI-powered career guide")

ok, message = test_connection()
if ok:
    st.success(message)
else:
    st.error(f"Database connection failed: {message}")

st.markdown("""
Use the sidebar to navigate:
- **Resume Analysis**: upload your resume
- **Skill Gap**: compare against a job
- **Learning Roadmap**: your personalized plan
- **Mock Interview**: practice with AI feedback
""")