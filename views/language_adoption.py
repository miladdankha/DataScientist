"""Curriculum recommendations backed by the survey's technology and role questions."""
from dataclasses import dataclass

import pandas as pd
import streamlit as st

from get_data import ANSWERS
from logic import (
    ALL_LEVELS,
    COLUMNS,
    MIN_RESPONDENTS,
    language_adoption_counts,
    load_survey,
    paired_use_vs_desire,
    population,
)
from ui import bars, conclusion, current_population, dumbbell, figure_header, population_note, remembered, table_view

WORLDWIDE = "All countries"
USED, WANTED = "Used (%)", "Wanted (%)"


@dataclass(frozen=True)
class Course:
    title: str
    teaching: str
    project: str
    cohort: str
    roles: tuple[str, ...]
    question: str
    technologies: tuple[str, ...]


COURSES = (
    Course(
        "Web development",
        "HTML/CSS and JavaScript, followed by **TypeScript, React and a Node.js API**.",
        "Build a web app backed by a SQL database. The mobile course can reuse its API.",
        "front-end, back-end and full-stack developers",
        ("Developer, front-end", "Developer, back-end", "Developer, full-stack"),
        "WebFramework",
        ("React", "Node.js"),
    ),
    Course(
        "App development",
        "**Kotlin for Android**, with Swift as an iOS extension.",
        "Build a mobile client for the web API that keeps essential data available offline.",
        "mobile developers",
        ("Developer, mobile",),
        "Languages",
        ("Kotlin", "Swift", "Dart"),
    ),
    Course(
        "Cybersecurity",
        "**Python and Bash** for defensive automation, with a **Rust workshop** on memory safety.",
        "Analyse synthetic logs and write a small Rust parser that practises ownership and borrowing.",
        "cybersecurity or InfoSec professionals",
        ("Cybersecurity or InfoSec professional",),
        "Languages",
        ("Python", "Bash/Shell (all shells)", "Rust"),
    ),
    Course(
        "Artificial intelligence",
        "**Python and SQL** for data preparation, model training and evaluation.",
        "Train a baseline model and explain its errors on a held-out dataset.",
        "AI/ML engineers, data scientists and data engineers",
        ("AI/ML engineer", "Data scientist", "Data engineer"),
        "Languages",
        ("Python", "SQL"),
    ),
)


@st.cache_data(show_spinner="Preparing international benchmarks…")
def worldwide_profiles(path, modification_ns, columns):
    """Load the benchmark once. The file timestamp and loaded columns are part of the cache key."""
    return population(load_survey(path), WORLDWIDE)[list(columns)]


def course_evidence(group, course):
    cohort = group.loc[group["Role"].isin(course.roles)]
    table, n = paired_use_vs_desire(cohort, course.question)
    # A listed technology with no selections in a nonempty cohort has a share of zero.
    table = table.set_index("Technology").reindex(course.technologies, fill_value=0).reset_index()
    return table, n


def show_course(course, table, n, region, experience, selected_n):
    st.subheader(course.title)
    st.markdown(course.teaching)
    st.markdown(f"**Project** · {course.project}")

    question = "web technology" if course.question == "WebFramework" else "language"
    band = "" if experience == ALL_LEVELS else f" · {experience.lower()} of professional experience"
    st.caption(f"2026 · {region} · {course.cohort}{band} · n = {n:,} paired {question} responses")
    if selected_n < MIN_RESPONDENTS and n > selected_n:
        st.caption(f"Worldwide benchmark across all experience levels · sidebar selection n = {selected_n:,}")
    if not n:
        st.info("This cohort has no paired responses for these questions.")
        return
    if n < MIN_RESPONDENTS:
        st.warning(f"Only {n:,} paired responses. A few answers can change the percentages substantially.")

    dumbbell(
        table, "Technology", USED, WANTED, ("Used in the past year", "Want to use next year"),
        "Share of respondents (%)", list(course.technologies),
        ("Technology", ("Used", "d"), (USED, ".1f"), ("Wanted", "d"), (WANTED, ".1f")),
    )
    table_view(table, [USED, WANTED], label="View counts and percentages", **{"Gap (points)": "%+.1f"})


def show_language_explorer(group, region, experience):
    with st.expander("Explore interest in an individual language"):
        counts, paired = language_adoption_counts(group)
        if not paired or not counts:
            st.info("No respondents in the sidebar selection reported a desired language and answered both questions.")
            return

        languages = sorted(counts)
        language = remembered(st.selectbox, "Language", "adoption_language", "Rust", languages)
        split = counts[language]
        total = sum(split.values())
        prospective = split["No reported past-year use"]
        figure_header(
            f"{prospective:,} of {total:,} people interested in {language} did not report past-year use",
            population_note(region, total, f"who answered both questions and want to use {language}", experience)
            + f" · {paired:,} answered both language questions before selecting the language",
            total,
        )
        table = pd.DataFrame(split.items(), columns=["Past-year use", "Respondents"])
        table["Share (%)"] = 100 * table["Respondents"] / total
        bars(table, "Share (%)", "Past-year use", "Share of interested respondents (%)", list(split),
             ("Past-year use", ("Respondents", "d"), ("Share (%)", ".1f")))
        table_view(table, ["Share (%)"])


def render(group, region):
    st.title("Technology curriculum")

    _, experience = current_population()
    evidence = [course_evidence(group, course) for course in COURSES]
    worldwide = None
    if any(n < MIN_RESPONDENTS for _, n in evidence):
        columns = tuple(column for column in COLUMNS if column.startswith(("Languages", "WebFramework"))) + ("Role",)
        worldwide = worldwide_profiles(ANSWERS, ANSWERS.stat().st_mtime_ns, columns)

    course_results = list(zip(COURSES, evidence, strict=True))
    for row in (course_results[:2], course_results[2:]):
        for column, (course, (table, selected_n)) in zip(st.columns(2), row, strict=True):
            n, location, band = selected_n, region, experience
            if worldwide is not None and n < MIN_RESPONDENTS:
                benchmark, benchmark_n = course_evidence(worldwide, course)
                if benchmark_n > n:
                    table, n, location, band = benchmark, benchmark_n, WORLDWIDE, ALL_LEVELS
            with column, st.container(border=True):
                show_course(course, table, n, location, band, selected_n)

    show_language_explorer(group, region, experience)
    with st.expander("How to read the survey figures"):
        st.markdown(
            "- **Used and wanted** use the same respondents, who answered both questions for the "
            "technology family shown. Each person can select multiple technologies.\n"
            "- **Role** is the respondent’s main role. For example, the mobile chart shows "
            "language use among mobile developers. The survey has no dedicated comparison of mobile frameworks.\n"
            "- **Population** is limited to respondents who code as a primary part of their job. "
            "When the sidebar selection yields fewer than 30 paired responses, a larger worldwide "
            "benchmark across all experience levels is shown when available.\n"
            "- **Wanted** measures intent for next year. In the language explorer, someone who "
            "did not report using a language in the past year may have used it earlier.\n"
            "- The proposed courses and projects are teaching choices informed by the survey.\n\n"
            "[Stack Overflow Developer Survey 2026](https://survey.stackoverflow.co/2026/technology/data)"
        )
    conclusion(
        "Teach the web API before the mobile project, reuse Python across cybersecurity and AI, "
        "and put Rust in a focused cybersecurity workshop on memory safety."
    )
