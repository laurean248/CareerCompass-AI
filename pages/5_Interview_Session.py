import os
import streamlit as st
from database import create_session, get_answers, save_answer
from modules.speech_to_text import transcribe_audio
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


def do_transcribe(path, q, sid, idx, text_key):
    """Runs before the page reruns, so it may set the text box's value."""
    st.session_state.pop("stt_error", None)
    try:
        text = transcribe_audio(path)
        st.session_state[text_key] = text
        save_answer(sid, idx, q, transcript=text)
        st.session_state["stt_ok"] = "Transcribed and saved. Fix any mistakes below."
    except Exception as e:
        st.session_state["stt_error"] = str(e)


def do_save_text(q, sid, idx, text_key):
    text = st.session_state.get(text_key, "").strip()
    if text:
        save_answer(sid, idx, q, transcript=text)
        st.session_state["stt_ok"] = "Answer text saved."
    else:
        st.session_state["stt_error"] = "The answer box is empty."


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
    done = sum(1 for a in answers.values() if a.get("transcript"))
    st.write(f"{done} answers have text. Days 19-20 add scoring and feedback.")
    st.button("← Back to the last question", on_click=go, args=(-1,))
    st.stop()

# ---- current question ----
q = questions[idx]
st.subheader(f"Question {idx + 1} of {len(questions)}")
st.caption(f"{q['skill']} · {q['difficulty']} · {q['type']}")
st.markdown(f"### {q['question']}")

audio_path = os.path.join(AUDIO_DIR, f"session{sid}_q{idx + 1}.wav")

audio = st.audio_input("Record your answer", key=f"audio_{sid}_{idx}")
if audio is not None:
    data = audio.getvalue()
    saved_flag = f"saved_{sid}_{idx}_{len(data)}"
    if not st.session_state.get(saved_flag):
        with open(audio_path, "wb") as f:
            f.write(data)
        save_answer(sid, idx, q, audio_path=audio_path)
        st.session_state[saved_flag] = True
        answers = get_answers(sid)
    st.success("Recording saved.")
elif os.path.exists(audio_path):
    st.caption("Your saved recording:")
    st.audio(audio_path)

has_audio = os.path.exists(audio_path)

# ---- transcript box ----
text_key = f"text_{sid}_{idx}"
if text_key not in st.session_state:
    st.session_state[text_key] = (answers.get(idx) or {}).get("transcript") or ""

b1, b2, _ = st.columns([1, 1, 3])
b1.button("Transcribe recording", on_click=do_transcribe,
          args=(audio_path, q, sid, idx, text_key), disabled=not has_audio,
          type="primary")
b2.button("Save answer text", on_click=do_save_text, args=(q, sid, idx, text_key))

if st.session_state.get("stt_error"):
    st.error(st.session_state["stt_error"])
if st.session_state.get("stt_ok"):
    st.success(st.session_state["stt_ok"])

st.text_area("Your answer (transcript, or type it if you have no microphone)",
             key=text_key, height=180)

n1, n2, _ = st.columns([1, 1, 4])


def go_and_clear(delta):
    st.session_state.pop("stt_error", None)
    st.session_state.pop("stt_ok", None)
    go(delta)


n1.button("← Previous", on_click=go_and_clear, args=(-1,), disabled=(idx == 0))
n2.button("Next →" if idx < len(questions) - 1 else "Finish",
          on_click=go_and_clear, args=(1,))