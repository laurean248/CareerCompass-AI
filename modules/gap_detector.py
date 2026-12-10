def detect_gaps(match_results: list[dict]) -> list[dict]:
    """Keep only Missing/Partial skills and rank them by priority."""
    gaps = []
    for r in match_results:
        if r["status"] == "Matched":
            continue

        importance_weight = 1.0 if r["importance"] == "Required" else 0.5
        gap_size = 1.0 - r["similarity"]          # bigger gap = more to learn
        priority = round(importance_weight * gap_size * 100)

        if priority >= 60:
            level = "High"
        elif priority >= 30:
            level = "Medium"
        else:
            level = "Low"

        gaps.append({
            "skill": r["job_skill"],
            "importance": r["importance"],
            "status": r["status"],
            "current_closest": r["closest_resume_skill"] or "-",
            "priority_score": priority,
            "priority": level,
        })
    return sorted(gaps, key=lambda g: -g["priority_score"])