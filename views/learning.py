"""Axis page: how people learn to code. Population: every respondent, not only professionals. Display only."""
import streamlit as st

from analysis.learning import (
    ALL_AGES,
    ALL_DEGREES,
    DEGREES,
    OTHER_AGES,
    SKILLS,
    YOUNG_GROUP,
    age_options,
    by_age,
    by_degree,
    channels_by_age,
    code_and_ai,
    conclusion,
    degree_options,
    new_skill_by_degree,
)
from logic import MIN_RESPONDENTS
from ui import EVERYONE, figure_header, grouped_bars, population_note, question, remembered, table_view
from ui import conclusion as conclude


def render(group, region):
    st.title("How people learn to code")
    question(
        "Where do people learn new coding and AI skills today, and what is left for the school "
        "compared with documentation, online resources and AI tools?"
    )
    st.caption(
        f"Population: {EVERYONE} · country of residence: {region}. "
        "The shared professional-experience filter does not apply on this page, because students and "
        "hobbyists often have no professional experience."
    )
    with st.sidebar:
        st.header("Learning filters")
        age = remembered(st.selectbox, "Age", "learn_age", ALL_AGES, age_options(),
                         help="Does not apply to the age comparison, which compares 18-24 with other ages.")
        degree = remembered(st.selectbox, "Highest diploma", "learn_degree", ALL_DEGREES, degree_options(),
                            help="Does not apply to the diploma comparison.")

    def who(apply_age=True, apply_degree=True):
        parts = [EVERYONE]
        if apply_age and age != ALL_AGES:
            parts.append(f"aged {age.replace(' years old', '')}")
        if apply_degree and degree != ALL_DEGREES:
            parts.append(f"diploma: {degree.lower()}")
        return " · ".join(parts)

    age_tab, ai_tab, degree_tab = st.tabs(
        ["Channels: 18-24 versus other ages", "Learning to code and learning AI", "New skills by diploma"]
    )
    with age_tab:
        age_comparison(by_degree(group, degree), region, who(apply_age=False))
    with ai_tab:
        code_versus_ai(by_degree(by_age(group, age), degree), region, who())
    with degree_tab:
        skills_by_degree(by_age(group, age), region, who(apply_degree=False))

    with st.expander("Definitions and limits"):
        st.markdown(
            "- **Population**: every respondent, whatever their relation to code, filtered by country of "
            "residence.\n"
            "- **Channels**: the survey lists the same channels for learning to code (LearnCodeHow) and learning "
            "AI (LearnAIHow) with different capitalization; `analysis/learning.py` maps both to one label. "
            "“Other, please specify” counts in the base but is not shown.\n"
            "- **New skills**: “a coding skill or language” is a “Yes” to LearnCode; “AI programming or AI "
            "tooling” is any “Yes” answer to LearnAI (on my own, at work, or both). Each share uses the "
            "respondents with that diploma who answered the question.\n"
            "- “Prefer not to say” (age) and “Other” (diploma) are left out of the comparisons."
        )
    conclude(conclusion(by_degree(group, degree)))


def age_comparison(group, region, who):
    long, n_young, n_others = channels_by_age(group)
    n = n_young + n_others
    figure_header("How people learned to code in the past year, by age",
                  population_note(region, n, "who answered how they learned to code", who=who)
                  + f" · {n_young:,} aged 18-24, {n_others:,} other stated ages", min(n_young, n_others))
    if long.empty:
        st.info("No respondent in this population answered how they learned to code.")
        return
    order = long.loc[long["Age group"].eq(YOUNG_GROUP)].sort_values("Share (%)", ascending=False)["Channel"].tolist()
    grouped_bars(long, "Channel", "Share (%)", "Age group", [YOUNG_GROUP, OTHER_AGES],
                 "Share of the age group's respondents (%)", order or None,
                 ("Channel", "Age group", ("Respondents", "d"), ("Base", "d"), ("Share (%)", ".1f")))
    table_view(long, ["Share (%)"])


def code_versus_ai(group, region, who):
    long, n_code, n_ai = code_and_ai(group)
    figure_header("Learning to code and learning AI, side by side",
                  population_note(region, n_code, "who answered how they learned to code", who=who)
                  + f" · n = {n_ai:,} respondents who answered how they learned AI",
                  min(n_code, n_ai))
    if long.empty:
        st.info("No respondent in this population answered the learning questions.")
        return
    order = long.loc[long["Learning"].eq("Learning to code")].sort_values("Share (%)", ascending=False)["Channel"].tolist()
    grouped_bars(long, "Channel", "Share (%)", "Learning", ["Learning to code", "Learning AI"],
                 "Share of respondents who answered each question (%)", order or None,
                 ("Channel", "Learning", ("Respondents", "d"), ("Base", "d"), ("Share (%)", ".1f")))
    table_view(long, ["Share (%)"])


def skills_by_degree(group, region, who):
    table = new_skill_by_degree(group)
    n = int(table.loc[table["Skill"].eq(SKILLS["LearnCode"]), "Base"].sum())
    figure_header("Learned a new skill in the past year, by highest diploma",
                  population_note(region, n, "who answered the coding-skill question and stated a diploma", who=who),
                  n)
    small = table.loc[table["Base"].lt(MIN_RESPONDENTS), "Diploma"].unique().tolist()
    if small:
        st.warning(f"Fewer than {MIN_RESPONDENTS} respondents for: {', '.join(small)}. Read these bars with care.",
                   icon=":material/warning:")
    if n == 0:
        st.info("No respondent in this population answered with a diploma.")
        return
    grouped_bars(table, "Diploma", "Share (%)", "Skill", list(SKILLS.values()),
                 "Share of the diploma's respondents who answered (%)", list(DEGREES.values()),
                 ("Diploma", "Skill", ("Respondents", "d"), ("Base", "d"), ("Share (%)", ".1f")))
    table_view(table, ["Share (%)"])
