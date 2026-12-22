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

job_skills = st.session_state.get("job_skills") or []
job_skill_names = [s["skill"] for s in job_skills]
default_focus = [s for s in job_skill_names if s in bank_skills] or bank_skills[:3]

st.subheader("Question bank")
c1, c2, c3 = st.columns(3)
focus = c1.multiselect("Skills to practice", bank_skills, default=default_focus)
n = c2.slider("Number of questions", 3, 15, 6)
levels = c3.multiselect("Difficulty", DIFFICULTIES, default=DIFFICULTIES)

if st.button("Draw questions from bank"):
    if not focus:
        st.warning("Pick at least one skill.")
    else:
        qs = pick_questions(focus, n, levels or DIFFICULTIES)
        for q in qs:
            q["source"] = "Bank"
        st.session_state["interview_questions"] = qs

st.subheader("AI questions for this job")
if not job_skills:
    st.caption("Analyze a job on the Skill Gap page to unlock AI questions.")
else:
    n_ai = st.slider("Number of AI questions", 3, 10, 5, key="n_ai")
    if st.button("Generate AI questions"):
        from modules.question_generator import generate_questions
        with st.spinner("Writing questions for this role..."):
            try:
                st.session_state["interview_questions"] = generate_questions(
                    st.session_state.get("job_title", ""),
                    job_skills,
                    st.session_state.get("skill_gaps") or [],
                    st.session_state.get("resume_skills") or [],
                    n_ai,
                    levels or DIFFICULTIES,
                )
            except Exception as e:
                st.warning(f"AI questions unavailable ({e}). Using the question bank instead.")
                qs = pick_questions(focus or default_focus, n_ai, levels or DIFFICULTIES)
                for q in qs:
                    q["source"] = "Bank"
                st.session_state["interview_questions"] = qs

questions = st.session_state.get("interview_questions")
if questions:
    st.divider()
    st.subheader(f"Your practice set ({len(questions)} questions)")
    for i, q in enumerate(questions, start=1):
        tag = "🤖 AI" if q.get("source") == "AI" else "📚 Bank"
        with st.expander(
            f"Q{i} · {q['skill']} · {q['difficulty']} · {q['type']} · {tag}",
            expanded=(i == 1),
        ):
            st.markdown(f"**{q['question']}**")
            if st.checkbox("Show what a good answer covers", key=f"pts_{i}"):
                for p in q["points"]:
                    st.markdown(f"- {p}")
    st.caption("Days 17-20 add voice answers, scoring and feedback.")

with st.expander(f"Browse the whole bank ({len(bank)} questions)"):
    st.dataframe(bank[["skill", "difficulty", "type", "question"]], width="stretch")