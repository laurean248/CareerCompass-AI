def detect_gaps(match_results: list[dict]) -> list[dict]:
    gaps = []
    for r in match_results:
        needed = r["needed_level"]
        have = r["your_level"]
        shortfall = needed - have
        if shortfall <= 0:
            continue  # you already meet or exceed the requirement

        weight = 1.0 if r["importance"] == "Required" else 0.5
        priority = round(weight * (shortfall / 5) * 100)
        level = "High" if priority >= 40 else "Medium" if priority >= 20 else "Low"

        gaps.append({
            "skill": r["job_skill"],
            "importance": r["importance"],
            "needed_level": needed,
            "your_level": have,
            "shortfall": round(shortfall, 1),
            "priority_score": priority,
            "priority": level,
        })
    return sorted(gaps, key=lambda g: -g["priority_score"])