import streamlit as st
from database import (
    get_resume, latest_resume_id, get_job, latest_job_id, get_latest_roadmap,
)


def set_resume(resume_id: int):
    r = get_resume(resume_id)
    if not r:
        return
    st.session_state["resume_id"] = r["id"]
    st.session_state["resume_name"] = r["filename"]
    st.session_state["resume_text"] = r["text"]
    st.session_state["resume_skills"] = r["skills"]
    for k in ("learning_plan", "skill_gaps", "roadmap"):
        st.session_state.pop(k, None)


def set_job(job_id: int):
    j = get_job(job_id)
    if not j:
        return
    st.session_state["job_id"] = j["id"]
    st.session_state["job_title"] = j["title"]
    st.session_state["jd_text_saved"] = j["jd_text"]
    st.session_state["job_skills"] = j["skills"]
    for k in ("learning_plan", "skill_gaps"):
        st.session_state.pop(k, None)
    roadmap = get_latest_roadmap(j["id"])
    if roadmap:
        st.session_state["roadmap"] = roadmap
    else:
        st.session_state.pop("roadmap", None)


def ensure_plan():
    """Rebuild the gaps and learning plan if they are missing."""
    if st.session_state.get("learning_plan"):
        return
    rs = st.session_state.get("resume_skills")
    js = st.session_state.get("job_skills")
    if not rs or not js:
        return
    from modules.skill_matcher import match_skills
    from modules.gap_detector import detect_gaps
    from modules.learning_order import order_gaps
    gaps = detect_gaps(match_skills(rs, js))
    st.session_state["skill_gaps"] = gaps
    st.session_state["learning_plan"] = order_gaps(gaps, rs) if gaps else []


def ensure_loaded():
    """Call at the top of every page: reload the latest saved work."""
    try:
        if "resume_skills" not in st.session_state:
            rid = latest_resume_id()
            if rid:
                set_resume(rid)
        if "job_skills" not in st.session_state:
            jid = latest_job_id()
            if jid:
                set_job(jid)
        ensure_plan()
    except Exception as e:
        st.warning(f"Could not load saved data from MySQL: {e}")