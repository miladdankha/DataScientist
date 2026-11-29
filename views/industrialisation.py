"""Axis page: industrialisation (cloud, containers, packages, build, IaC, testing). Display only."""
import streamlit as st

from analysis.industrialisation import (
    ALL_ROLES,
    TOOL_CATEGORIES,
    by_role,
    conclusion,
    platform_use_vs_desire,
    role_options,
    testing_tools,
    tools_by_role,
)
from logic import MIN_RESPONDENTS
from ui import (
    bars,
    dumbbell,
    figure_header,
    heatmap,
    population_note,
    question,
    remembered,
    table_view,
)
from ui import conclusion as conclude


def render(group, region, experience):
    st.title("Industrialisation")
    question(
        "Beyond writing code, which tools for shipping, packaging and testing software should "
        "every engineering student practise before graduating?"
    )
    with st.sidebar:
        st.header("Industrialisation filters")
        role = remembered(st.selectbox, "Role", "ind_role", ALL_ROLES, role_options(group, minimum=10),
                          help="Roles with at least 10 respondents in the population.")
        category = remembered(st.selectbox, "Tool category", "ind_category", "Containers and orchestration",
                              TOOL_CATEGORIES)
        minimum = remembered(
            st.slider, "Minimum respondents per tool or role", "ind_min", MIN_RESPONDENTS,
            min_value=5, max_value=200, step=5,
            help="Hides testing tools with fewer users and roles with fewer respondents in the heatmap.",
        )
    if minimum < MIN_RESPONDENTS:
        st.warning(f"The minimum is set to {minimum}: tools and roles with fewer than {MIN_RESPONDENTS} "
                   "respondents are shown, and their shares are unstable.", icon=":material/warning:")

    who = "professional developers (code is a primary part of their job)" + (
        "" if role == ALL_ROLES else f" whose role is “{role}”")
    focus = by_role(group, role)
    use_tab, test_tab, role_tab = st.tabs(["Use versus desire", "Testing tools", "Tools by role"])
    with use_tab:
        use_versus_desire(focus, category, region, experience, who)
    with test_tab:
        testing(focus, minimum, region, experience, who)
    with role_tab:
        role_heatmap(group, category, minimum, region, experience)

    with st.expander("Definitions and limits"):
        st.markdown(
            "- **Tool categories** are an explicit grouping of the survey's single CloudPlat question "
            "(cloud platforms, containers and orchestration tools, package managers, build tools and "
            "infrastructure as code), written in `analysis/industrialisation.py`.\n"
            "- **Use versus desire** compares past-year use with desired use next year on the same "
            "respondents: those who answered both questions.\n"
            "- **Admiration**: users who also want to use the tool next year, divided by users who answered "
            "the next-year question. This is the survey's “admired” rate.\n"
            "- **Role** is the respondent's main role in the past year."
        )
    conclude(conclusion(focus, category))


def use_versus_desire(group, category, region, experience, who):
    table, n = platform_use_vs_desire(group, category)
    figure_header(
        f"{category}: used in the past year → wanted next year",
        population_note(region, n, "who answered both questions", experience, who) + " · up to 12 tools",
        n,
    )
    if table.empty:
        st.info("No tool of this category was reported in this population.")
        return
    top = table.head(12)
    dumbbell(top, "Technology", "Used (%)", "Wanted (%)", ("Used in the past year", "Want next year"),
             "Share of respondents who answered both questions (%)", top["Technology"].tolist(),
             ("Technology", ("Used", "d"), ("Used (%)", ".1f"), ("Wanted", "d"), ("Wanted (%)", ".1f")))
    table_view(table, ["Used (%)", "Wanted (%)"], **{"Gap (points)": "%+.1f"})


def testing(group, minimum, region, experience, who):
    table, n = testing_tools(group, minimum)
    note = population_note(region, n, "who answered the testing-tools question", experience, who)
    if table.empty:
        figure_header("Testing tools", note, n)
        st.info(f"No testing tool has at least {minimum} users in this population. Lower the minimum.")
        return
    order = table["Technology"].tolist()
    left, right = st.columns(2)
    with left:
        figure_header("Testing tools by past-year use", note, n)
        bars(table, "Usage (%)", "Technology", "Share of respondents (%)", order,
             ("Technology", ("Users", "d"), ("Usage (%)", ".1f")))
    with right:
        figure_header("Admiration: users who want to keep it",
                      note + " · base: each tool's users who answered the next-year question",
                      int(table["Users who answered next year"].min()))
        bars(table, "Retention (%)", "Technology", "Share of the tool's users (%)", order,
             ("Technology", ("Retained", "d"), ("Users who answered next year", "d"), ("Retention (%)", ".1f")))
    table_view(table.rename(columns={"Retention (%)": "Admiration (%)"}), ["Usage (%)", "Admiration (%)"])


def role_heatmap(group, category, minimum, region, experience):
    long, roles, tools, n = tools_by_role(group, category, min_role=minimum)
    figure_header(
        f"{category} by role",
        population_note(region, n, "who answered the past-year question, in the roles shown", experience)
        + f" · roles with at least {minimum} respondents (up to 10) · all roles, whatever the role filter",
        n,
    )
    if len(roles) == 0 or long.empty:
        st.info(f"No role has at least {minimum} respondents here. Lower the minimum.")
        return
    st.write("Each cell: share of that role's respondents who used the tool in the past year.")
    heatmap(long, "Tool", "Role", "Share (%)", tools, roles, "Share of the role (%)",
            ("Role", "Tool", ("Users", "d"), ("Respondents", "d"), ("Share (%)", ".1f")))
    table_view(long, ["Share (%)"])
