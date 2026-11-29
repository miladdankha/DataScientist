from pathlib import Path

import streamlit as st

from get_data import ANSWERS, SCHEMA, fetch
from logic import COLUMNS, load_survey, population
from ui import current_population, population_filter, population_note, volunteer_banner
from views import ai, database_choices, home, industrialisation, language_adoption, learning

st.set_page_config(page_title="Technologies · Engineering School", layout="wide")


@st.cache_data(show_spinner="Loading the 2026 survey…")
def cached_survey(path: Path, modification_ns: int, columns: tuple):
    """The cache key includes the file's modification time and the list of columns loaded.

    Streamlit hashes this function's own code, not load_survey's: without `columns` in the key, a
    running server would keep serving a survey loaded with an older column list.
    """
    return load_survey(path)


if not ANSWERS.is_file() or not SCHEMA.is_file():
    try:
        with st.spinner("Downloading and verifying the official survey files…"):
            fetch()
    except (OSError, ValueError) as exc:
        st.error(f"The survey files could not be loaded: {exc}")
        if st.button("Retry download"):
            st.rerun()
        st.stop()

survey = cached_survey(ANSWERS, ANSWERS.stat().st_mtime_ns, tuple(COLUMNS))


def professionals():
    """The shared population filter applied to professional developers."""
    region, experience = current_population()
    return population(survey, region, experience), region, experience


def home_page():
    home.render(survey, PAGES)


def adoption_page():
    """Milad's page is left untouched; the banner and population caption are added around it."""
    group, region, experience = professionals()
    volunteer_banner()
    st.caption(population_note(region, len(group), "in the population", experience))
    language_adoption.render(group, region)


def database_page():
    database_choices.render(*professionals())


def industrialisation_page():
    industrialisation.render(*professionals())


def ai_page():
    ai.render(*professionals())


def learning_page():
    """Every respondent, not only professionals; the experience filter does not apply."""
    region, _ = current_population()
    learning.render(population(survey, region, professionals_only=False), region)


PAGES = {
    "home": st.Page(home_page, title="Home", icon=":material/home:", url_path="home", default=True),
    "adoption": st.Page(adoption_page, title="Language adoption", icon=":material/translate:", url_path="language-adoption"),
    "databases": st.Page(database_page, title="Database choices", icon=":material/database:", url_path="database-choices"),
    "industrialisation": st.Page(industrialisation_page, title="Industrialisation", icon=":material/deployed_code:", url_path="industrialisation"),
    "ai": st.Page(ai_page, title="AI in development", icon=":material/smart_toy:", url_path="ai-in-development"),
    "learning": st.Page(learning_page, title="How people learn to code", icon=":material/school:", url_path="learning-to-code"),
}

navigation = st.navigation(list(PAGES.values()))
if navigation.title != PAGES["home"].title:
    population_filter(survey)
navigation.run()
