"""Main dashboard: the fixed message for the sponsor and the evidence behind it. Display only."""
import streamlit as st

from analysis.home import CORE, FRANCE, OPTION, REST, axis_figures, conclusion, kpis, region_comparison
from logic import MIN_RESPONDENTS, paired_use_vs_desire, population
from ui import (
    EVERYONE,
    dumbbell,
    figure_header,
    grouped_bars,
    population_note,
    question,
    table_view,
)
from ui import conclusion as conclude

MESSAGE = "Keep the SQL and Python core, and open a Rust option"
CARDS = [
    ("adoption", "Language adoption", "Who wants Rust without having used it yet?"),
    ("databases", "Database choices", "Which second database for a lab next to PostgreSQL?"),
    ("industrialisation", "Industrialisation", "Which tools for shipping and testing should students practise?"),
    ("ai", "AI in development", "What should students do with AI, and how far should they trust it?"),
    ("learning", "How people learn to code", "Where do young people learn to code today?"),
]


def render(survey, pages):
    question("What should the engineering school change in next year's curriculum?")
    st.title(MESSAGE)
    st.caption(
        "Recommendation to the engineering school · 2026 Stack Overflow Developer Survey · "
        "this page always uses professional developers in France (and outside France for the comparison); "
        "the sidebar population filter applies to the other pages."
    )

    france = population(survey, "France")
    figures = kpis(france)
    sql, python, rust = (figures[language] for language in CORE + [OPTION])
    paired = figures["paired"]
    columns = st.columns(4)
    columns[0].metric("Respondents in France", f"{figures['respondents']:,}", border=True,
                      help="Professional developers living in France who took the survey.")
    columns[1].metric("Used SQL · Python in the past year", f"{sql['Used (%)']:.0f}% · {python['Used (%)']:.0f}%",
                      border=True, help=f"{sql['Used']:.0f} and {python['Used']:.0f} of the {paired:,} respondents "
                                        "who answered both language questions.")
    columns[2].metric(f"{OPTION}: wanted minus used", f"{rust['Gap (points)']:+.0f} points", border=True,
                      help=f"Same {paired:,} respondents: {rust['Wanted (%)']:.0f}% want {OPTION} next year, "
                           f"{rust['Used (%)']:.0f}% used it in the past year.")
    columns[3].metric("Use AI tools at work", f"{figures['ai_share']:.0f}%", border=True,
                      help=f"{figures['ai_users']:,} of {figures['ai_answered']:,} respondents who answered.")
    st.caption(population_note("France", paired, "who answered both language questions")
               + f" · AI: n = {figures['ai_answered']:,} who answered the AI question")
    if paired < MIN_RESPONDENTS:
        st.warning(f"Only {paired} respondents behind these figures.", icon=":material/warning:")

    languages, n = paired_use_vs_desire(france, "Languages")
    top = languages.head(10)
    figure_header("Languages: used in the past year → wanted next year · France",
                  population_note("France", n, "who answered both language questions") + " · the 10 most used",
                  n)
    dumbbell(top, "Technology", "Used (%)", "Wanted (%)", ("Used in the past year", "Want next year"),
             "Share of respondents who answered both questions (%)", top["Technology"].tolist(),
             ("Technology", ("Used", "d"), ("Used (%)", ".1f"), ("Wanted", "d"), ("Wanted (%)", ".1f")))
    st.caption("Read each row from the blue dot (used in the past year) to the orange dot (wanted next year). "
               "A dot further right means more respondents.")
    table_view(languages, ["Used (%)", "Wanted (%)"], **{"Gap (points)": "%+.1f"})

    st.subheader("Explore each axis")
    cards = axis_figures(survey)
    for row in (CARDS[:3], CARDS[3:]):
        for column, (key, title, prompt) in zip(st.columns(3), row):
            value, detail = cards[key]
            with column.container(border=True):
                st.markdown(f"**{title}**")
                st.caption(prompt)
                st.markdown(f"### {value}")
                st.write(detail)
                st.page_link(pages[key], label=f"Open {title}", icon=":material/arrow_forward:")
    st.caption("Card figures: professional developers in France, except “How people learn to code” "
               f"({EVERYONE} in France). Volunteers, not all developers.")

    comparison = region_comparison(survey)
    bases = comparison.drop_duplicates(["Region", "Base"])
    figure_header("France and the rest of the world",
                  "2026 Stack Overflow Developer Survey · professional developers (code is a primary part of their "
                  "job) · " + " · ".join(f"{row.Region}: n = {row.Base:,}" for row in bases.itertuples())
                  + " (languages: answered both questions; AI: answered the AI question) · volunteers, not all developers",
                  int(comparison["Base"].min()))
    grouped_bars(comparison, "Indicator", "Share (%)", "Region", [FRANCE, REST],
                 "Share of respondents who answered (%)", comparison["Indicator"].drop_duplicates().tolist(),
                 ("Region", "Indicator", ("Respondents", "d"), ("Base", "d"), ("Share (%)", ".1f")))
    table_view(comparison, ["Share (%)"])

    with st.expander("Methodology and population"):
        st.markdown(
            "- **Source**: [2026 Stack Overflow Developer Survey](https://survey.stackoverflow.co/2026/), public "
            "responses, downloaded and checked by SHA-256 checksum. Only the 2026 survey is used.\n"
            "- **Respondents are volunteers** who answered an online survey. Shares describe them, not all "
            "developers, and not the French job market.\n"
            "- **Professional developers**: respondents who answered “I create code as a primary part of my "
            "job”. France means the reported country of residence.\n"
            "- **Used → wanted**: both shares use the same respondents, those who answered both the past-year "
            "and the next-year language questions, so the gap compares like with like.\n"
            "- **Uses AI tools at work**: selected at least one type of AI tool, rather than “I don’t use AI tools”.\n"
            f"- Every figure states its population and number of respondents, and warns below {MIN_RESPONDENTS}.\n"
            "- Wanting to use a language next year is a signal of interest, not of hiring demand."
        )
    conclude(conclusion(survey))
