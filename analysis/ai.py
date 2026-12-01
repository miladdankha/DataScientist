"""AI in development axis: what professionals hand to AI or keep, trust by seniority, LLM vendors.

Columns: AISelect, AIWorkCurrentlyUse, AIWorkDoNotPlanToUse (the base also uses the three other
answers of the same grid: AIWorkExpectMore, AIWorkExpectLess, AIWorkNotInWorkflow), AITrust,
AIWorkNext, LLMHaveWorkedWith, YearsCode.
"""
import pandas as pd

from logic import band_labels, in_band, option_matrix, option_ranking

NO_AI = "I don’t use AI tools"  # exact answer text, with a typographic apostrophe
ALL_TOOLS = "All respondents"
ALL_YEARS = "All coding experience"
# Total years of coding, including education (YearsCode): lower bound included, upper excluded.
YEARS_CODE = {
    ALL_YEARS: (None, None),
    "Under 5 years": (0, 5),
    "5 to 9 years": (5, 10),
    "10 to 19 years": (10, 20),
    "20 years or more": (20, None),
}
GRID = ["AIWorkCurrentlyUse", "AIWorkExpectMore", "AIWorkExpectLess", "AIWorkDoNotPlanToUse", "AIWorkNotInWorkflow"]
USE, REFUSE = "Currently use AI for it", "Do not use AI for it and do not plan to"
# From least to most trust. "Not sure / I do not use AI tools" is left out.
TRUST_LEVELS = [
    "I do not trust it for most work tasks",
    "I trust it for low-risk work tasks only",
    "I trust it when I can easily verify the output",
    "I trust it for many tasks, but not important work decisions",
    "I trust it for many tasks, including important work decisions",
]


def tool_options(group):
    """ALL_TOOLS, then each type of AI tool respondents could select, most selected first."""
    table, _ = option_ranking(group, "AISelect")
    return [ALL_TOOLS] + [tool for tool in table["Technology"] if tool != NO_AI]


def by_tool(group, tool):
    """Respondents who selected this type of AI tool; everyone for ALL_TOOLS."""
    if tool == ALL_TOOLS:
        return group
    users = option_matrix(group, "AISelect")
    ids = users.index[users[tool]] if tool in users.columns else users.index[:0]
    return group.loc[group.index.isin(ids)]


def by_years(group, band):
    """Respondents whose total years of coding fall in `band`."""
    return group.loc[in_band(group["YearsCode"], YEARS_CODE[band])]


def ai_use_share(group):
    """Respondents who use at least one AI tool at work, among those who answered AISelect."""
    answered = option_matrix(group, "AISelect")
    users = answered.drop(columns=[NO_AI], errors="ignore").any(axis=1)
    n = len(answered)
    return int(users.sum()), n, (100 * users.sum() / n if n else 0.0)


def task_balance(group):
    """For each workflow task: share who use AI for it now, and share who do not and do not plan to.

    Base: respondents who answered at least one row of the workflow grid. Returns the table and n.
    """
    answered = pd.Index([])
    for column in GRID:
        answered = answered.union(group[column].dropna().index)
    n = len(answered)
    use = option_matrix(group, "AIWorkCurrentlyUse").sum()
    refuse = option_matrix(group, "AIWorkDoNotPlanToUse").sum()
    tasks = use.index.union(refuse.index)
    table = pd.DataFrame({
        "Task": tasks,
        "Use": use.reindex(tasks, fill_value=0).to_numpy(dtype=int),
        "Refuse": refuse.reindex(tasks, fill_value=0).to_numpy(dtype=int),
    })
    table["Use (%)"] = 100 * table["Use"] / n if n else 0.0
    table["Refuse (%)"] = 100 * table["Refuse"] / n if n else 0.0
    table["Balance (points)"] = table["Use (%)"] - table["Refuse (%)"]
    return table.sort_values(["Balance (points)", "Task"], ascending=[False, True], ignore_index=True), n


def trust_by_years(group):
    """Distribution of trust levels within each band of total coding experience (rows sum to 100%).

    Returns the long table (Experience, Trust, Respondents, Band respondents, Share (%)) and n.
    """
    bands = band_labels(group["YearsCode"], YEARS_CODE)
    trust = group["AITrust"]
    kept = bands.notna() & trust.isin(TRUST_LEVELS).fillna(False)
    order = [band for band in YEARS_CODE if band != ALL_YEARS]
    counts = pd.crosstab(bands[kept], trust[kept]).reindex(index=order, columns=TRUST_LEVELS, fill_value=0)
    long = counts.stack().rename("Respondents").reset_index()
    long.columns = ["Experience", "Trust", "Respondents"]
    sizes = counts.sum(axis=1)
    long["Band respondents"] = long["Experience"].map(sizes).astype(int)
    long["Share (%)"] = (100 * long["Respondents"] / long["Band respondents"].where(long["Band respondents"].gt(0))).fillna(0.0)
    long["Respondents"] = long["Respondents"].astype(int)
    return long, int(kept.sum())


def llm_vendors(group):
    """Respondents and share per LLM vendor used for work in the past year."""
    return option_ranking(group, "LLMHaveWorkedWith")


def verification(group):
    """What respondents do with an AI answer before using it (AIWorkNext)."""
    return option_ranking(group, "AIWorkNext")


def conclusion(group):
    """One sentence for the end of the page, computed from the current population."""
    users, answered, share = ai_use_share(group)
    tasks, n_tasks = task_balance(group)
    checks, n_checks = verification(group)
    if answered == 0 or tasks.empty or checks.empty:
        return "Too few respondents answered the AI questions in this population to draw a conclusion."
    delegated = tasks.sort_values(["Use (%)", "Task"], ascending=[False, True]).iloc[0]
    kept = tasks.sort_values(["Refuse (%)", "Task"], ascending=[False, True]).iloc[0]
    as_is = checks.set_index("Technology")["Share (%)"].get("Use as-is", 0.0)
    return (
        f"{share:.0f}% of {answered:,} respondents use AI tools at work; the task most handed to AI is "
        f"“{delegated['Task'].lower()}” ({delegated['Use (%)']:.0f}% of {n_tasks:,}), the one most kept away from it "
        f"is “{kept['Task'].lower()}” ({kept['Refuse (%)']:.0f}%), and only {as_is:.0f}% of {n_checks:,} use AI "
        "answers as-is, so the school should teach students to check AI output, not just to produce it."
    )
