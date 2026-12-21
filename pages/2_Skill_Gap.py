import pandas as pd
import streamlit as st
import plotly.express as px
from modules.gap_detector import detect_gaps
from modules.job_analyzer import analyze_job
from modules.learning_order import order_gaps
from modules.resources import get_resources

st.set_page_config(page_title="Skill Gap", page_icon="🎯", layout="wide")
st.title("🎯 Skill Gap Analysis")

job_title = st.text_input("Target role", placeholder="e.g. Data Analyst")
jd_text = st.text_area("Paste the job description", height=300)

if st.button("Analyze job"):
    if not jd_text.strip():
        st.warning("Please paste a job description first.")
    else:
        st.session_state["job_title"] = job_title
        st.session_state["job_skills"] = analyze_job(jd_text)
        st.session_state.pop("roadmap", None)  # clear old roadmap for a new job

job_skills = st.session_state.get("job_skills")

if job_skills:
    st.subheader(f"Skills required for {st.session_state.get('job_title') or 'this role'}")
    st.dataframe(pd.DataFrame(job_skills), width="stretch")

    resume_skills = st.session_state.get("resume_skills")
    if resume_skills:
        from modules.skill_matcher import match_skills

        # 1. Match results
        results = match_skills(resume_skills, job_skills)
        st.subheader("Skill match results")
        st.dataframe(pd.DataFrame(results), width="stretch")

        total_needed = sum(r["needed_level"] for r in results)
        total_have = sum(min(r["your_level"], r["needed_level"]) for r in results)
        overall = round(100 * total_have / total_needed) if total_needed else 0
        st.metric("Overall match", f"{overall}%")

        # 2. Gaps
        gaps = detect_gaps(results)
        st.session_state["skill_gaps"] = gaps

        st.subheader("Your skill gaps (highest priority first)")
        if gaps:
            st.dataframe(pd.DataFrame(gaps), width="stretch")

            fig = px.bar(
                pd.DataFrame(gaps),
                x="priority_score", y="skill", color="priority",
                orientation="h",
                color_discrete_map={"High": "#e74c3c", "Medium": "#f39c12", "Low": "#2ecc71"},
                title="Skill gaps by priority",
            )
            fig.update_layout(yaxis={"categoryorder": "total ascending"})
            st.plotly_chart(fig, width="stretch")

            # 3. Learning order
            plan = order_gaps(gaps, resume_skills)
            st.session_state["learning_plan"] = plan

            st.subheader("Suggested learning order")
            st.dataframe(
                pd.DataFrame(plan)[["step", "skill", "importance", "priority", "note"]],
                width="stretch",
            )

            # 4. Roadmap (LLM)
            st.divider()
            hours = st.slider("Study hours per week", 3, 30, 8)
            if st.button("Generate roadmap"):
                from modules.roadmap_generator import generate_roadmap
                with st.spinner("Writing your roadmap..."):
                    try:
                        st.session_state["roadmap"] = generate_roadmap(
                            st.session_state.get("job_title", ""), plan, hours
                        )
                    except Exception as e:
                        st.error(f"Could not generate roadmap: {e}")

            roadmap = st.session_state.get("roadmap")
            if roadmap:
                st.subheader("Your learning roadmap")
                st.write(roadmap.get("summary", ""))

                for ph in roadmap.get("phases", []):
                    with st.expander(
                        f"{ph.get('title', 'Phase')} ({ph.get('weeks', '')})", expanded=True
                    ):
                        st.markdown("**Skills:** " + ", ".join(ph.get("skills", [])))

                        st.markdown("**Goals**")
                        for g in ph.get("goals", []):
                            st.markdown(f"- {g}")

                        st.markdown("**Assignments**")
                        assignments = ph.get("assignments", [])
                        if not assignments:
                            st.caption("No assignments returned for this phase.")
                        for a in assignments:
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
                                st.markdown(
                                    f"- [{res['title']}]({res['url']}) "
                                    f"({res['type']}, for {skill})"
                                )

                        st.markdown(f"**Project:** {ph.get('practice_project', '')}")
                        st.markdown(f"**Milestone:** {ph.get('milestone', '')}")

                st.info(roadmap.get("final_tip", ""))

                with st.expander("Debug: raw roadmap data"):
                    st.json(roadmap)
        else:
            st.success("No gaps found. Your resume covers this role.")
    else:
        st.info("Upload your resume on the Resume Analysis page to see the comparison.")
elif job_skills is not None:
    st.info("No known skills found. Add more skills to data/skills.csv.")