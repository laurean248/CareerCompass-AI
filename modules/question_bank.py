import os
import random
import pandas as pd

BANK_PATH = os.path.join("data", "interview_questions.csv")
DIFFICULTIES = ["Easy", "Medium", "Hard"]


def load_bank() -> pd.DataFrame:
    df = pd.read_csv(BANK_PATH).fillna("")
    df["points"] = df["key_points"].apply(
        lambda s: [p.strip() for p in str(s).split("|") if p.strip()]
    )
    return df


def pick_questions(skills: list[str], n: int = 5,
                   difficulties: list[str] | None = None,
                   include_behavioral: bool = True, seed=None) -> list[dict]:
    """Pick up to n questions for the given skills, spread across skills."""
    df = load_bank()
    if difficulties:
        df = df[df["difficulty"].isin(difficulties)]
    rng = random.Random(seed)

    tech = df[df["skill"].isin(skills)]
    behav = df[df["skill"] == "General"]

    n_behav = min(len(behav), max(1, n // 4)) if include_behavioral else 0
    n_tech = n - n_behav

    chosen = []
    # round-robin over skills so one skill doesn't dominate
    pools = {s: g.sample(frac=1, random_state=rng.randint(0, 10_000)).to_dict("records")
             for s, g in tech.groupby("skill")}
    order = list(pools)
    rng.shuffle(order)
    while len(chosen) < n_tech and any(pools.values()):
        for s in order:
            if pools[s] and len(chosen) < n_tech:
                chosen.append(pools[s].pop())

    if n_behav:
        chosen += behav.sample(n_behav, random_state=rng.randint(0, 10_000)).to_dict("records")

    # fill any shortfall (few matching skills) with other questions
    if len(chosen) < n:
        used = {q["question"] for q in chosen}
        rest = df[~df["question"].isin(used)]
        extra = rest.sample(min(n - len(chosen), len(rest)),
                            random_state=rng.randint(0, 10_000))
        chosen += extra.to_dict("records")

    rng.shuffle(chosen)
    return chosen