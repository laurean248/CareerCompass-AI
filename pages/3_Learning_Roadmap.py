import streamlit as st
from database import save_roadmap
from modules.resources import get_resources
from modules.state import ensure_loaded

st.set_page_config(page_title="Learning Roadmap", page_icon="🗺️", layout="wide")
st.title("🗺️ Learning Roadmap")

ensure_loaded()

plan = st.session_state.get("learning_plan")
role = st.session_state.get("job_title", "")

if not plan:
    st.info(
        "No learning plan yet. Upload your resume on **Resume Analysis**, then "
        "analyze a job on **Skill Gap**, and come back here."
    )
    st.stop()

st.caption(f"Target role: {role or 'Not specified'} · {len(plan)} skills to learn")

with st.expander("Your learning order", expanded=False):
    for p in plan:
        note = f" ({p['note']})" if p.get("note") else ""
        st.markdown(f"{p['step']}. **{p['skill']}**: {p['priority']} priority{note}")

hours = st.slider("Study hours per week", 3, 30, 8)

if st.button("Generate roadmap"):
    from modules.roadmap_generator import generate_roadmap
    with st.spinner("Writing your roadmap..."):
        try:
            rm = generate_roadmap(role, plan, hours)
            st.session_state["roadmap"] = rm
            save_roadmap(st.session_state.get("job_id"),
                         st.session_state.get("resume_id"), hours, rm)
        except Exception as e:
            st.error(f"Could not generate roadmap: {e}")

def roadmap_to_markdown(rm: dict, role_name: str) -> str:
    lines = [f"# Learning Roadmap: {role_name or 'Career plan'}", "", rm.get("summary", ""), ""]
    for ph in rm.get("phases", []):
        lines += [f"## {ph.get('title', 'Phase')} ({ph.get('weeks', '')})", ""]
        lines.append("**Skills:** " + ", ".join(ph.get("skills", [])))
        lines += ["", "**Goals**"] + [f"- {g}" for g in ph.get("goals", [])]
        lines += ["", "**Assignments**"]
        for a in ph.get("assignments", []):
            lines.append(f"- {a.get('difficulty', '')}: {a.get('task', '')} -> {a.get('deliverable', '')}")
        lines += ["", "**Resources**"]
        seen = set()
        for skill in ph.get("skills", []):
            for res in get_resources(skill):
                if res["url"] not in seen:
                    seen.add(res["url"])
                    lines.append(f"- [{res['title']}]({res['url']}) ({skill})")
        lines += ["", f"**Project:** {ph.get('practice_project', '')}",
                  f"**Milestone:** {ph.get('milestone', '')}", ""]
    lines.append(f"_{rm.get('final_tip', '')}_")
    return "\n".join(lines)


roadmap = st.session_state.get("roadmap")
if roadmap:
    st.subheader("Your roadmap")
    st.write(roadmap.get("summary", ""))

    phases = roadmap.get("phases", [])
    st.progress(0.0, text=f"{len(phases)} phases")

    for i, ph in enumerate(phases, start=1):
        with st.expander(
            f"Phase {i}: {ph.get('title', '')} ({ph.get('weeks', '')})", expanded=(i == 1)
        ):
            st.markdown("**Skills:** " + ", ".join(ph.get("skills", [])))

            st.markdown("**Goals**")
            for g in ph.get("goals", []):
                st.markdown(f"- {g}")

            st.markdown("**Assignments**")
            for a in ph.get("assignments", []):
                st.markdown(
                    f"- **{a.get('difficulty', '')}:** {a.get('task', '')} "
                    f"→ *{a.get('deliverable', '')}*"
                )

            st.markdown("**Resources**")
            seen = set()
            for skill in ph.get("skills", []):
                for res in get_resources(skill):
                    if res["url"] in seen:
                        continue
                    seen.add(res["url"])
                    st.markdown(f"- [{res['title']}]({res['url']}) ({res['type']}, for {skill})")

            st.markdown(f"**Project:** {ph.get('practice_project', '')}")
            st.markdown(f"**Milestone:** {ph.get('milestone', '')}")

    st.info(roadmap.get("final_tip", ""))

    st.download_button(
        "Download roadmap (Markdown)",
        data=roadmap_to_markdown(roadmap, role),
        file_name="learning_roadmap.md",
        mime="text/markdown",
    )