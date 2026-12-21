import os
import pandas as pd

PREREQ_PATH = os.path.join("data", "prerequisites.csv")


def _load_prereqs() -> dict[str, set[str]]:
    prereqs: dict[str, set[str]] = {}
    if os.path.exists(PREREQ_PATH):
        for _, r in pd.read_csv(PREREQ_PATH).iterrows():
            prereqs.setdefault(r["skill"], set()).add(r["requires"])
    return prereqs


def _all_prereqs(skill: str, prereqs: dict, seen=None) -> set[str]:
    """Every direct and indirect prerequisite of a skill."""
    seen = seen if seen is not None else set()
    for p in prereqs.get(skill, ()):
        if p not in seen:
            seen.add(p)
            _all_prereqs(p, prereqs, seen)
    return seen


def order_gaps(gaps: list[dict], resume_skills: list[dict]) -> list[dict]:
    """Sort gaps so prerequisites come first. Adds blocking prerequisites
    the user is missing, even if the job didn't list them."""
    prereqs = _load_prereqs()
    have = {s["skill"] for s in resume_skills}
    gap_names = {g["skill"] for g in gaps}
    by_name = {g["skill"]: dict(g) for g in gaps}

    # add missing prerequisites that the job never mentioned
    for g in gaps:
        for p in _all_prereqs(g["skill"], prereqs):
            if p not in have and p not in by_name:
                by_name[p] = {
                    "skill": p, "importance": "Foundation",
                    "needed_level": 2, "your_level": 0, "shortfall": 2,
                    "priority_score": 15, "priority": "Low",
                    "note": f"prerequisite for {g['skill']}",
                }

    names = set(by_name)
    # dependencies limited to skills actually in the plan
    deps = {n: {p for p in _all_prereqs(n, prereqs) if p in names} for n in names}

    ordered, done = [], set()
    while len(ordered) < len(names):
        ready = [n for n in names - done if deps[n] <= done]
        if not ready:               # safety: break any accidental cycle
            ready = list(names - done)
        ready.sort(key=lambda n: -by_name[n]["priority_score"])
        pick = ready[0]
        ordered.append(pick)
        done.add(pick)

    result = []
    for step, n in enumerate(ordered, start=1):
        item = by_name[n]
        item["step"] = step
        item.setdefault("note", "")
        result.append(item)
    return result