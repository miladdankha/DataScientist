"""Axis page: AI in development, framed for the school. Display only."""
import streamlit as st

from analysis.ai import (
    ALL_TOOLS,
    ALL_YEARS,
    TRUST_LEVELS,
    YEARS_CODE,
    ai_use_share,
    by_tool,
    by_years,
    conclusion,
    llm_vendors,
    task_balance,
    tool_options,
    trust_by_years,
    verification,
)
from logic import MIN_RESPONDENTS
from ui import BLUE, ORANGE, PROFESSIONALS, bars, figure_header, population_note, question, remembered, table_view, tooltip
from ui import conclusion as conclude

# Ordered trust scale: two hues around a neutral grey midpoint ("trust when I can verify").
TRUST_COLORS = ["#c4501b", "#f2a77a", "#bdbdbd", "#8cb9ee", "#1f63b5"]


def render(group, region, experience):
    st.title("AI in development")
    question(
        "Which development tasks should students learn to do with AI, which should they keep doing "
        "themselves, and how much should they trust what AI produces?"
    )
    with st.sidebar:
        st.header("AI filters")
        years = remembered(st.selectbox, "Total coding experience", "ai_years", ALL_YEARS, YEARS_CODE,
                           help="Years of coding including education (YearsCode). "
                                "Does not apply to the trust chart, which compares these bands.")
        tool = remembered(st.selectbox, "AI tool used at work", "ai_tool", ALL_TOOLS, tool_options(group))

    who = PROFESSIONALS + ("" if tool == ALL_TOOLS else f" who use “{tool.lower()}”")
    who_years = who + ("" if years == ALL_YEARS else f" · {years.lower()} of coding")
    users_of_tool = by_tool(group, tool)
    focus = by_years(users_of_tool, years)

    users, answered, share = ai_use_share(focus)
    checks, n_checks = verification(focus)
    shares = checks.set_index("Technology")["Share (%)"] if len(checks) else {}
    cols = st.columns(3)
    cols[0].metric("Use AI tools at work", f"{share:.0f}%", help=f"{users:,} of {answered:,} respondents who answered.",
                   border=True)
    cols[1].metric("Run AI output locally before using it", f"{shares.get('Run it locally', 0):.0f}%",
                   help=f"Base: {n_checks:,} respondents who answered.", border=True)
    cols[2].metric("Use AI answers as-is", f"{shares.get('Use as-is', 0):.0f}%",
                   help=f"Base: {n_checks:,} respondents who answered.", border=True)
    st.caption(population_note(region, answered, "who answered whether they use AI tools", experience, who_years))

    tasks_tab, trust_tab, llm_tab = st.tabs(["Tasks handed to AI or kept", "Trust by seniority", "LLMs used"])
    with tasks_tab:
        tasks(focus, region, experience, who_years)
    with trust_tab:
        trust(users_of_tool, region, experience, who)
    with llm_tab:
        vendors(focus, region, experience, who_years)

    with st.expander("Definitions and limits"):
        st.markdown(
            "- **Tasks**: for each part of the workflow, respondents chose one answer among currently use AI, "
            "expect to use it more, expect to use it less, do not use it and do not plan to, and not part of "
            "my workflow. The base counts respondents who answered at least one row; the chart shows the "
            "first and the fourth answers.\n"
            "- **Trust**: one answer per respondent. “Not sure / I do not use AI tools” is left out.\n"
            "- **Coding experience** counts years of coding including education (YearsCode). The shared "
            "sidebar filter is professional experience (WorkExp), a different question.\n"
            "- Professionals' current practice is a signal for the curriculum, not a measure of what "
            "students will need in five years."
        )
    conclude(conclusion(focus))


def tasks(group, region, experience, who):
    table, n = task_balance(group)
    figure_header("Tasks professionals hand to AI, and tasks they keep",
                  population_note(region, n, "who answered the workflow question", experience, who), n)
    if table.empty:
        st.info("No respondent in this population answered the workflow question.")
        return
    order = table["Task"].tolist()
    long = table.melt(id_vars=["Task"], value_vars=["Use (%)", "Refuse (%)"], var_name="Answer", value_name="Share (%)")
    long["Answer"] = long["Answer"].map({"Use (%)": "Currently use AI for it",
                                         "Refuse (%)": "Do not use AI and do not plan to"})
    long["Signed"] = long["Share (%)"].where(long["Answer"].eq("Currently use AI for it"), -long["Share (%)"])
    st.vega_lite_chart(long, {
        "height": 22 * len(order),
        "mark": {"type": "bar", "cornerRadiusEnd": 4},
        "encoding": {
            "x": {"field": "Signed", "type": "quantitative", "scale": {"domain": [-100, 100]},
                  "axis": {"labelExpr": "abs(datum.value) + '%'"},
                  "title": "← keep away from AI · share of respondents · use AI now →"},
            "y": {"field": "Task", "type": "nominal", "sort": order, "title": None},
            "color": {"field": "Answer", "type": "nominal",
                      "scale": {"domain": ["Currently use AI for it", "Do not use AI and do not plan to"],
                                "range": [BLUE, ORANGE]},
                      "legend": {"orient": "top", "title": None}},
            "tooltip": tooltip("Task", "Answer", ("Share (%)", ".1f")),
        },
    }, width="stretch")
    table_view(table, ["Use (%)", "Refuse (%)"], **{"Balance (points)": "%+.1f"})


def trust(group, region, experience, who):
    long, n = trust_by_years(group)
    figure_header("Trust in AI output by total coding experience",
                  population_note(region, n, "who answered the trust question", experience, who)
                  + " · each bar sums to 100%", n)
    small = long.drop_duplicates("Experience")
    small = small.loc[small["Band respondents"].lt(MIN_RESPONDENTS)]
    if len(small):
        bands = ", ".join(f"{band} ({size})" for band, size in zip(small["Experience"], small["Band respondents"]))
        st.warning(f"Fewer than {MIN_RESPONDENTS} respondents in: {bands}. Read these bars with care.",
                   icon=":material/warning:")
    if n == 0:
        st.info("No respondent in this population answered the trust question.")
        return
    st.vega_lite_chart(long, {
        "mark": {"type": "bar"},
        "encoding": {
            "x": {"field": "Share (%)", "type": "quantitative", "stack": "normalize",
                  "axis": {"format": "%"}, "title": "Share of the band's respondents"},
            "y": {"field": "Experience", "type": "nominal", "sort": [b for b in YEARS_CODE if b != ALL_YEARS],
                  "title": None},
            "color": {"field": "Trust", "type": "nominal", "sort": TRUST_LEVELS,
                      "scale": {"domain": TRUST_LEVELS, "range": TRUST_COLORS},
                      "legend": {"orient": "bottom", "columns": 1, "title": None}},
            "order": {"field": "TrustRank", "type": "quantitative"},
            "tooltip": tooltip("Experience", "Trust", ("Respondents", "d"), ("Band respondents", "d"),
                               ("Share (%)", ".1f")),
        },
        "transform": [{"calculate": f"indexof({TRUST_LEVELS}, datum.Trust)", "as": "TrustRank"}],
    }, width="stretch")
    table_view(long, ["Share (%)"])


def vendors(group, region, experience, who):
    table, n = llm_vendors(group)
    figure_header("LLM vendors used for work in the past year",
                  population_note(region, n, "who answered the LLM question", experience, who)
                  + " · up to 12 vendors", n)
    if table.empty:
        st.info("No respondent in this population answered the LLM question.")
        return
    bars(table.head(12), "Share (%)", "Technology", "Share of respondents who answered (%)",
         tip=("Technology", ("Respondents", "d"), ("Share (%)", ".1f")))
    table_view(table, ["Share (%)"])
