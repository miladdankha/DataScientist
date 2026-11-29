"""Axis page: database choices (usage and retention, second lab database, co-usage). Display only."""
import math

import streamlit as st

from analysis.database_choices import (
    MIN_CO_USERS,
    MIN_LIFT,
    co_usage,
    conclusion,
    database_retention,
    second_database,
)
from logic import MIN_RESPONDENTS
from ui import (
    BLUE,
    GREY,
    bars,
    figure_header,
    heatmap,
    population_note,
    question,
    remembered,
    table_view,
    tooltip,
)
from ui import conclusion as conclude

ANSWERED = "who answered the database question"


def render(group, region, experience):
    st.title("Database choices")
    question(
        "Students already learn a relational database. Which databases do professionals use and keep, "
        "and which second database would make the most useful comparison lab?"
    )
    every_database, answered = database_retention(group)
    if answered == 0:
        st.info("No respondent in this population answered the database question.")
        return

    with st.sidebar:
        st.header("Database filters")
        min_users = remembered(
            st.slider, "Minimum users per database", "db_min_users", MIN_RESPONDENTS,
            min_value=5, max_value=200, step=5,
            help=f"Databases with fewer users are hidden. Below {MIN_RESPONDENTS}, shares are unstable.",
        )
        start = remembered(
            st.selectbox, "Starting database", "db_start", "PostgreSQL", sorted(every_database["Technology"])
        )
    if min_users < MIN_RESPONDENTS:
        st.warning(
            f"The minimum is set to {min_users} users: databases with fewer than {MIN_RESPONDENTS} users "
            "are shown, and their shares are unstable.",
            icon=":material/warning:",
        )

    note = population_note(region, answered, ANSWERED, experience)
    usage_tab, lab_tab, heatmap_tab = st.tabs(
        ["Usage and retention", "Second database for a lab", "Co-usage heatmap"]
    )
    with usage_tab:
        usage_and_retention(group, min_users, note, answered)
    with lab_tab:
        lab_partner(group, start, min_users, region, experience)
    with heatmap_tab:
        co_usage_heatmap(group, min_users, note, answered)

    with st.expander("Definitions and limits"):
        st.markdown(
            "- **Users**: respondents who reported extensive development work in the database "
            "during the past year.\n"
            "- **Usage**: users divided by respondents who selected at least one database "
            "(including “Other”).\n"
            "- **Retention**: users who also selected the database for next year, divided by "
            "users who answered the next-year question (the survey's “admired” rate). "
            "Users who skipped that question are left out.\n"
            "- **Lift**: share of starting-database users who also use a database, divided by "
            "the same share among respondents who did not use the starting database.\n"
            f"- **Recommended second database**: at least {MIN_CO_USERS} co-users and a lift "
            f"of at least {MIN_LIFT}.\n"
            "- Two selections mean use by the same person in the past year, not necessarily on "
            "the same project."
        )
    conclude(conclusion(group, start))


def usage_and_retention(group, min_users, note, answered):
    table, _ = database_retention(group, min_users)
    if table.empty:
        st.info(f"No database has at least {min_users} users in this population. Lower the minimum.")
        return
    order = table["Technology"].tolist()
    left, right = st.columns(2)
    with left:
        figure_header("Past-year usage", note, answered)
        bars(table, "Usage (%)", "Technology", "Share of respondents (%)", order,
             ("Technology", "Users", ("Usage (%)", ".1f")))
    with right:
        figure_header(
            "Retention: users who want to keep it",
            note + " · base: each database's users who answered the next-year question",
            int(table["Users who answered next year"].min()),
        )
        bars(table, "Retention (%)", "Technology", "Share of the database's users (%)", order,
             ("Technology", "Retained", "Users who answered next year", ("Retention (%)", ".1f")))
    table_view(table, ["Usage (%)", "Retention (%)"])


def lab_partner(group, start, min_users, region, experience):
    table, n_users, n_others = second_database(group, start, min_users)
    figure_header(
        f"Which second database next to {start}?",
        population_note(region, n_users + n_others, ANSWERED, experience)
        + f" · {n_users:,} used {start}, {n_others:,} did not",
        n_users,
    )
    if table.empty:
        st.info(f"No other database has at least {min_users} {start} users in this population.")
        return

    finite = table.loc[table["Lift"].map(math.isfinite)].copy()
    finite["Status"] = finite["Recommended"].map({True: "Meets the rule", False: "Does not meet the rule"})
    if not finite.empty:
        st.vega_lite_chart(finite, {
            "layer": [
                {
                    "mark": {"type": "bar", "cornerRadiusEnd": 4},
                    "encoding": {
                        "x": {"field": "Lift", "type": "quantitative",
                              "title": f"Lift versus respondents who did not use {start} (×)"},
                        "y": {"field": "Technology", "type": "nominal", "sort": "-x", "title": None},
                        "color": {"field": "Status", "type": "nominal",
                                  "scale": {"domain": ["Meets the rule", "Does not meet the rule"],
                                            "range": [BLUE, GREY]},
                                  "legend": {"orient": "top", "title": None}},
                        "tooltip": tooltip("Technology", ("Co-users", "d"), ("Share of users (%)", ".1f"),
                                           ("Share of non-users (%)", ".1f"), ("Lift", ".2f")),
                    },
                },
                {"mark": {"type": "rule", "strokeDash": [4, 4], "color": "#666666"},
                 "encoding": {"x": {"datum": MIN_LIFT}}},
            ]
        }, width="stretch")
        st.caption(
            f"Dashed line: lift of {MIN_LIFT}. A database must also have at least {MIN_CO_USERS} co-users. "
            "Databases no non-user reported have an infinite lift and appear only in the table."
        )
    table_view(table, ["Share of users (%)", "Share of non-users (%)"], Lift="%.2f")


def co_usage_heatmap(group, min_users, note, answered):
    pairs, order, _ = co_usage(group, min_users)
    figure_header(
        "Which databases are used together?",
        note + f" · databases with at least {min_users} users (up to 15)",
        answered,
    )
    if len(order) < 2:
        st.info(f"Fewer than two databases have at least {min_users} users. Lower the minimum.")
        return
    st.write(
        "Read across a row: the share of that database's users who also used the column's database. "
        "The matrix is not symmetric because databases have different numbers of users."
    )
    heatmap(pairs, "Also uses", "Database", "Share (%)", order, order, "Share of row users (%)",
            ("Database", "Also uses", ("Co-users", "d"), ("Share (%)", ".1f")))
    table_view(pairs, ["Share (%)"])
