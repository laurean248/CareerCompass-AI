import os
import streamlit as st
from database import create_session, get_answers, save_answer
from modules.state import ensure_loaded

st.set_page_config(page_title="Interview Session", page_icon="🎙️", layout="wide")
st.title("🎙️ Interview Session")

ensure_loaded()

AUDIO_DIR = os.path.join("uploads", "audio")
os.makedirs(AUDIO_DIR, exist_ok=True)

questions = st.session_state.get("interview_questions")
if not questions:
    st.info("No questions yet. Go to **Mock Interview**, draw or generate "
            "questions, then come back here.")
    st.stop()

st.info(
    f"🎯 Job: **{st.session_state.get('job_title') or 'none loaded'}**  ·  "
    f"📄 Resume: **{st.session_state.get('resume_name', 'none loaded')}**  ·  "
    f"{len(questions)} questions"
)


def start_interview():
    st.session_state["session_id"] = create_session(
        st.session_state.get("job_id"), st.session_state.get("resume_id")
    )
    st.session_state["q_idx"] = 0


def go(delta: int):
    st.session_state["q_idx"] = max(0, st.session_state["q_idx"] + delta)


if "session_id" not in st.session_state:
    st.write("When you are ready, start the interview. Answer out loud, "
             "as you would in a real one.")
    st.button("Start interview", on_click=start_interview, type="primary")
    st.stop()

sid = st.session_state["session_id"]
idx = st.session_state.get("q_idx", 0)
answers = get_answers(sid)

c1, c2 = st.columns([4, 1])
c1.progress(min(idx, len(questions)) / len(questions),
            text=f"{len(answers)} of {len(questions)} answered")
c2.button("Restart", on_click=start_interview)

# ---- finished ----
if idx >= len(questions):
    st.success(f"Interview complete: {len(answers)} of {len(questions)} questions answered.")
    st.write("Days 18-20 add transcription, scoring and feedback for these answers.")
    st.button("← Back to the last question", on_click=go, args=(-1,))
    st.stop()

# ---- current question ----
q = questions[idx]
st.subheader(f"Question {idx + 1} of {len(questions)}")
st.caption(f"{q['skill']} · {q['difficulty']} · {q['type']}")
st.markdown(f"### {q['question']}")

audio = st.audio_input("Record your answer", key=f"audio_{sid}_{idx}")
if audio is not None:
    data = audio.getvalue()
    path = os.path.join(AUDIO_DIR, f"session{sid}_q{idx + 1}.wav")
    saved_flag = f"saved_{sid}_{idx}_{len(data)}"
    if not st.session_state.get(saved_flag):
        with open(path, "wb") as f:
            f.write(data)
        save_answer(sid, idx, q, audio_path=path)
        st.session_state[saved_flag] = True
        answers = get_answers(sid)
    st.success("Answer saved.")

# play back an earlier recording for this question
prev = answers.get(idx)
if prev and prev.get("audio_path") and os.path.exists(prev["audio_path"]) and audio is None:
    st.caption("Your saved recording:")
    st.audio(prev["audio_path"])

with st.expander("No microphone? Type your answer instead"):
    typed = st.text_area("Your answer", value=(prev or {}).get("transcript") or "",
                         key=f"typed_{sid}_{idx}", height=150)
    if st.button("Save typed answer", key=f"save_typed_{sid}_{idx}"):
        if typed.strip():
            save_answer(sid, idx, q, transcript=typed.strip())
            st.success("Typed answer saved.")
        else:
            st.warning("Type something first.")

n1, n2, _ = st.columns([1, 1, 4])
n1.button("← Previous", on_click=go, args=(-1,), disabled=(idx == 0))
n2.button("Next →" if idx < len(questions) - 1 else "Finish", on_click=go, args=(1,))