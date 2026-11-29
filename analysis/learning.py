"""How people learn to code axis. Population: every respondent, not only professionals.

Columns: LearnCode, LearnCodeHow, LearnAI, LearnAIHow, Age, Education (YearsCode is not used: Age
already separates students from experienced developers).
"""
import pandas as pd

from logic import option_ranking

YOUNG = "18-24 years old"
ALL_AGES, ALL_DEGREES = "All ages", "All diplomas"
YOUNG_GROUP, OTHER_AGES = "18-24 years old", "Other ages"
AGES = [
    "Under 18 years old", "18-24 years old", "25-34 years old", "35-44 years old",
    "45-54 years old", "55-64 years old", "65 years or older",
]  # "Prefer not to say" is left out of every age comparison.
# Short labels for Education, from the lowest to the highest level. "Other, please specify" is left out.
DEGREES = {
    "Primary/elementary school": "Primary school",
    "Secondary school (e.g. American high school, German Realschule or Gymnasium, etc.)": "Secondary school",
    "Some college/university study without earning a degree": "Some university, no degree",
    "Associate degree (A.A., A.S., etc.)": "Associate degree",
    "Bachelor's degree (B.A., B.S., B.Eng., etc.)": "Bachelor's degree",
    "Master's degree (M.A., M.S., M.Eng., MBA, etc.)": "Master's degree",
    "Professional degree (JD, MD, Ph.D, Ed.D, etc.)": "Doctorate or professional degree",
}
# Harmonization of the learning channels: LearnCodeHow and LearnAIHow list the same channels with
# different capitalization. Both map to one short label.
CHANNELS = {
    "Technical documentation (is generated for/by the tool or system)": "Technical documentation",
    "AI codegen tools or AI-enabled apps": "AI code generation tools or AI apps",
    "AI CodeGen tools or AI-enabled apps": "AI code generation tools or AI apps",
    "Other online resources (e.g. standard search, forum, online community)": "Other online resources",
    "Videos (not associated with specific online course or certification)": "Videos",
    "Stack Overflow or Stack Exchange": "Stack Overflow or Stack Exchange",
    "Online courses or certification (includes all media types)": "Online courses or certification",
    "Online Courses or Certification (includes all media types)": "Online courses or certification",
    "Blogs or podcasts": "Blogs or podcasts",
    "Books / physical media": "Books",
    "Books / Physical media": "Books",
    "Colleague or on-the-job training": "Colleague or on-the-job training",
    "School (i.e., university, college, etc)": "School (university, college)",
    "School (i.e., University, College, etc)": "School (university, college)",
    "Games or coding challenges": "Games or coding challenges",
    "Coding bootcamp": "Coding bootcamp",
    "Coding Bootcamp": "Coding bootcamp",
}
SKILLS = {"LearnCode": "A coding skill or language", "LearnAI": "AI programming or AI tooling"}


def age_options():
    return [ALL_AGES] + AGES


def degree_options():
    return [ALL_DEGREES] + list(DEGREES.values())


def by_age(group, age):
    return group if age == ALL_AGES else group.loc[group["Age"].eq(age).fillna(False).astype(bool)]


def by_degree(group, degree):
    if degree == ALL_DEGREES:
        return group
    return group.loc[group["Education"].map(DEGREES.get, na_action="ignore").eq(degree).fillna(False).astype(bool)]


def channel_shares(group, column):
    """Share of respondents who answered `column` per harmonized channel ('Other' left out)."""
    table, n = option_ranking(group, column)
    table["Channel"] = table["Technology"].map(lambda label: CHANNELS.get(label, label))
    table = table.groupby("Channel", as_index=False)[["Respondents", "Share (%)"]].sum()
    return table.sort_values(["Respondents", "Channel"], ascending=[False, True], ignore_index=True), n


def _side_by_side(parts, series_name):
    """Combine {series: (table, n)} into one long table with each series' base."""
    frames = []
    for series, (table, n) in parts.items():
        frames.append(table.assign(**{series_name: series, "Base": n}))
    columns = ["Channel", series_name, "Respondents", "Base", "Share (%)"]
    long = pd.concat(frames, ignore_index=True) if frames else pd.DataFrame(columns=columns)
    return long[columns]


def channels_by_age(group):
    """Learning channels of 18-24 year olds versus every other stated age.

    Returns the long table, and the number of respondents who answered in each group.
    """
    young = group.loc[group["Age"].eq(YOUNG).fillna(False).astype(bool)]
    others = group.loc[(group["Age"].isin(AGES) & group["Age"].ne(YOUNG)).fillna(False).astype(bool)]
    parts = {YOUNG_GROUP: channel_shares(young, "LearnCodeHow"), OTHER_AGES: channel_shares(others, "LearnCodeHow")}
    return _side_by_side(parts, "Age group"), parts[YOUNG_GROUP][1], parts[OTHER_AGES][1]


def code_and_ai(group):
    """Channels used to learn to code and to learn AI, each on the respondents who answered it."""
    parts = {"Learning to code": channel_shares(group, "LearnCodeHow"),
             "Learning AI": channel_shares(group, "LearnAIHow")}
    return _side_by_side(parts, "Learning"), parts["Learning to code"][1], parts["Learning AI"][1]


def new_skill_by_degree(group):
    """Share who learned a new coding skill, and AI, in the past year, per diploma.

    LearnCode counts 'Yes'; LearnAI counts every 'Yes, …' answer. Each base is the respondents with
    that diploma who answered the question.
    """
    degrees = group["Education"].map(DEGREES.get, na_action="ignore")
    rows = []
    for column, skill in SKILLS.items():
        answered = group[column].notna() & degrees.notna()
        learned = group[column].str.startswith("Yes").fillna(False).astype(bool) & answered
        base = answered.groupby(degrees).sum()
        yes = learned.groupby(degrees).sum()
        for degree in DEGREES.values():
            n = int(base.get(degree, 0))
            count = int(yes.get(degree, 0))
            rows.append({"Diploma": degree, "Skill": skill, "Respondents": count, "Base": n,
                         "Share (%)": 100 * count / n if n else 0.0})
    return pd.DataFrame(rows)


def conclusion(group):
    """One sentence for the end of the page, computed from the current population."""
    by_age_table, n_young, n_others = channels_by_age(group)
    both, n_code, n_ai = code_and_ai(group)
    if n_young == 0 or n_others == 0 or n_ai == 0:
        return "Too few respondents answered the learning questions in this population to draw a conclusion."
    shares = by_age_table.set_index(["Age group", "Channel"])["Share (%)"]
    top_young = by_age_table.loc[by_age_table["Age group"].eq(YOUNG_GROUP)].iloc[0]
    school = "School (university, college)"
    ai_top = both.loc[both["Learning"].eq("Learning AI")].iloc[0]
    return (
        f"Among {n_young:,} respondents aged 18-24, the main way to learn to code in the past year was "
        f"{top_young['Channel'].lower()} ({top_young['Share (%)']:.0f}%), school was cited by "
        f"{shares.get((YOUNG_GROUP, school), 0):.0f}% (versus {shares.get((OTHER_AGES, school), 0):.0f}% of "
        f"{n_others:,} respondents of other ages), and the channel most cited for learning AI was "
        f"{ai_top['Channel'].lower()} ({ai_top['Share (%)']:.0f}% of {n_ai:,})."
    )
