import streamlit as st
from modules.question_bank import DIFFICULTIES, load_bank, pick_questions
from modules.state import ensure_loaded

st.set_page_config(page_title="Mock Interview", page_icon="🎤", layout="wide")
st.title("🎤 Mock Interview")

ensure_loaded()

st.info(
    f"🎯 Job: **{st.session_state.get('job_title') or 'none loaded'}**  ·  "
    f"📄 Resume: **{st.session_state.get('resume_name', 'none loaded')}**"
)

bank = load_bank()
bank_skills = sorted(set(bank["skill"]) - {"General"})

# Default focus: skills from the analyzed job that the bank covers
job_skill_names = [s["skill"] for s in st.session_state.get("job_skills") or []]
default_focus = [s for s in job_skill_names if s in bank_skills]
if not default_focus:
    default_focus = bank_skills[:3]

c1, c2, c3 = st.columns(3)
focus = c1.multiselect("Skills to practice", bank_skills, default=default_focus)
n = c2.slider("Number of questions", 3, 15, 6)
levels = c3.multiselect("Difficulty", DIFFICULTIES, default=DIFFICULTIES)

if st.button("Draw questions"):
    if not focus:
        st.warning("Pick at least one skill.")
    else:
        st.session_state["interview_questions"] = pick_questions(
            focus, n, levels or DIFFICULTIES
        )

questions = st.session_state.get("interview_questions")
if questions:
    st.subheader(f"Your practice set ({len(questions)} questions)")
    for i, q in enumerate(questions, start=1):
        with st.expander(
            f"Q{i} · {q['skill']} · {q['difficulty']} · {q['type']}", expanded=(i == 1)
        ):
            st.markdown(f"**{q['question']}**")
            if st.checkbox("Show what a good answer covers", key=f"pts_{i}"):
                for p in q["points"]:
                    st.markdown(f"- {p}")
    st.caption("Day 16 adds LLM-written role-specific questions. "
               "Days 17-20 add voice answers, scoring and feedback.")
else:
    st.write("Choose your skills and click **Draw questions** to start.")

with st.expander(f"Browse the whole bank ({len(bank)} questions)"):
    st.dataframe(bank[["skill", "difficulty", "type", "question"]], width="stretch")