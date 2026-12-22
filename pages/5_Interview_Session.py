import json
import os
import pandas as pd
import streamlit as st
from database import (
    create_session, get_answers, save_answer, save_evaluation,
)
from modules.answer_coach import get_coaching
from modules.answer_evaluator import WEIGHTS, evaluate_answer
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
    st.session_state.pop("stt_error", None)
    st.session_state.pop("stt_ok", None)
    st.session_state["q_idx"] = max(0, st.session_state["q_idx"] + delta)


def do_transcribe(path, q, sid, idx, text_key):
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


def do_evaluate(q, sid, idx, text_key):
    st.session_state.pop("stt_error", None)
    text = st.session_state.get(text_key, "").strip()
    if not text:
        st.session_state["stt_error"] = "Record or type an answer first."
        return
    try:
        save_answer(sid, idx, q, transcript=text)
        result = evaluate_answer(q, text)
        save_evaluation(sid, idx, result["overall"], result)
        st.session_state["stt_ok"] = "Answer scored."
    except Exception as e:
        st.session_state["stt_error"] = f"Could not score the answer: {e}"


def do_coach(q, sid, idx, text_key):
    st.session_state.pop("stt_error", None)
    row = get_answers(sid).get(idx) or {}
    if not row.get("feedback_json"):
        st.session_state["stt_error"] = "Score your answer first."
        return
    try:
        fb = json.loads(row["feedback_json"])
        text = st.session_state.get(text_key, "").strip()
        fb["coaching"] = get_coaching(q, text, fb)
        save_evaluation(sid, idx, fb["overall"], fb)
        st.session_state["stt_ok"] = "Coaching ready."
    except Exception as e:
        st.session_state["stt_error"] = f"Could not get coaching: {e}"


def do_followup(fu: dict, sid, idx, fu_text_key, result_key):
    st.session_state.pop("stt_error", None)
    text = st.session_state.get(fu_text_key, "").strip()
    if not text:
        st.session_state["stt_error"] = "Type your follow-up answer first."
        return
    try:
        fq = {
            "question": fu["question"], "skill": "Follow-up", "type": "Technical",
            "difficulty": "Medium", "points": fu.get("key_points", []),
        }
        st.session_state[result_key] = evaluate_answer(fq, text)
    except Exception as e:
        st.session_state["stt_error"] = f"Could not score the follow-up: {e}"


def show_result(fb: dict):
    st.markdown(f"### Score: {fb['overall']} / 10")
    cols = st.columns(len(WEIGHTS))
    for col, k in zip(cols, WEIGHTS):
        col.metric(k.capitalize(), f"{fb['criteria'][k]['score']} / 5")
    for k in WEIGHTS:
        reason = fb["criteria"][k].get("reason")
        if reason:
            st.markdown(f"- **{k.capitalize()}:** {reason}")
    left, right = st.columns(2)
    with left:
        st.markdown("**Covered**")
        for p in fb.get("covered", []) or ["Nothing from the key points"]:
            st.markdown(f"- ✅ {p}")
    with right:
        st.markdown("**Missed**")
        for p in fb.get("missed", []) or ["Nothing missed"]:
            st.markdown(f"- ❌ {p}")
    if fb.get("summary"):
        st.info(fb["summary"])


def show_coaching(co: dict, sid, idx):
    st.markdown("#### 🧑‍🏫 Coaching")
    st.markdown("**A strong answer might sound like this:**")
    st.success(co.get("model_answer", ""))
    st.markdown("**Tips for you**")
    for t in co.get("tips", []):
        st.markdown(f"- 💡 {t}")

    fu = co.get("follow_up") or {}
    if fu.get("question"):
        st.markdown("**Follow-up question**")
        st.markdown(f"> {fu['question']}")
        fu_text_key = f"fu_text_{sid}_{idx}"
        result_key = f"fu_result_{sid}_{idx}"
        st.text_area("Your follow-up answer (type it)", key=fu_text_key, height=120)
        st.button("Score follow-up answer", on_click=do_followup,
                  args=(fu, sid, idx, fu_text_key, result_key),
                  key=f"fu_btn_{sid}_{idx}")
        res = st.session_state.get(result_key)
        if res:
            st.markdown(f"**Follow-up score: {res['overall']} / 10**")
            if res.get("summary"):
                st.caption(res["summary"])
            for p in res.get("missed", []):
                st.markdown(f"- ❌ Missed: {p}")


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

# ---- finished: summary of all scores ----
if idx >= len(questions):
    rows, scores = [], []
    for i, q in enumerate(questions):
        a = answers.get(i) or {}
        sc = a.get("score")
        if sc is not None:
            scores.append(sc)
        rows.append({
            "#": i + 1, "skill": q["skill"], "difficulty": q["difficulty"],
            "question": q["question"],
            "score": "-" if sc is None else round(sc, 1),
        })
    st.success(f"Interview complete: {len(answers)} of {len(questions)} questions answered.")
    if scores:
        st.metric("Average score", f"{round(sum(scores) / len(scores), 1)} / 10")
    else:
        st.caption("No answers scored yet. Go back and click **Score my answer**.")
    st.dataframe(pd.DataFrame(rows), width="stretch")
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

text_key = f"text_{sid}_{idx}"
if text_key not in st.session_state:
    st.session_state[text_key] = (answers.get(idx) or {}).get("transcript") or ""

b1, b2, b3, _ = st.columns([1, 1, 1, 2])
b1.button("Transcribe recording", on_click=do_transcribe,
          args=(audio_path, q, sid, idx, text_key), disabled=not has_audio)
b2.button("Save answer text", on_click=do_save_text, args=(q, sid, idx, text_key))
b3.button("Score my answer", on_click=do_evaluate,
          args=(q, sid, idx, text_key), type="primary")

if st.session_state.get("stt_error"):
    st.error(st.session_state["stt_error"])
if st.session_state.get("stt_ok"):
    st.success(st.session_state["stt_ok"])

st.text_area("Your answer (transcript, or type it if you have no microphone)",
             key=text_key, height=180)

# ---- saved evaluation and coaching for this question ----
raw = (answers.get(idx) or {}).get("feedback_json")
if raw:
    try:
        fb = json.loads(raw)
        show_result(fb)
        if fb.get("coaching"):
            show_coaching(fb["coaching"], sid, idx)
        else:
            st.button("Get coaching and a follow-up question", on_click=do_coach,
                      args=(q, sid, idx, text_key), key=f"coach_{sid}_{idx}")
    except Exception:
        st.warning("Saved feedback could not be read. Score the answer again.")

n1, n2, _ = st.columns([1, 1, 4])
n1.button("← Previous", on_click=go, args=(-1,), disabled=(idx == 0))
n2.button("Next →" if idx < len(questions) - 1 else "Finish",
          on_click=go, args=(1,))