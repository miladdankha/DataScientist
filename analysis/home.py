"""Main dashboard: KPIs behind the sponsor message, France versus the rest of the world, axis cards.

The populations are fixed here (professional developers in France, and outside France), whatever the
shared sidebar filter, because the message to the sponsor is fixed.
"""
import pandas as pd

from analysis import ai, database_choices, industrialisation, learning
from logic import language_adoption_counts, paired_use_vs_desire, population

FRANCE, REST = "France", "Rest of the world"
CORE = ["SQL", "Python"]
OPTION = "Rust"


def _language_row(table, language):
    rows = table.set_index("Technology")
    if language in rows.index:
        return rows.loc[language]
    return pd.Series({"Used": 0, "Used (%)": 0.0, "Wanted": 0, "Wanted (%)": 0.0, "Gap (points)": 0.0})


def kpis(group):
    """The four KPIs for one population.

    SQL, Python and Rust shares use the same respondents: those who answered both language questions.
    """
    languages, paired = paired_use_vs_desire(group, "Languages")
    users, answered, share = ai.ai_use_share(group)
    result = {"respondents": len(group), "paired": paired, "ai_users": users, "ai_answered": answered,
              "ai_share": float(share)}
    for language in CORE + [OPTION]:
        row = _language_row(languages, language)
        result[language] = {key: float(row[key]) for key in ["Used", "Used (%)", "Wanted", "Wanted (%)", "Gap (points)"]}
    return result


def region_comparison(survey):
    """France versus the rest of the world on the indicators behind the message (long table)."""
    rows = []
    for label, region in [(FRANCE, "France"), (REST, "Outside France")]:
        figures = kpis(population(survey, region))
        for language in CORE + [OPTION]:
            for measure in ["Used", "Wanted"]:
                rows.append({
                    "Region": label,
                    "Indicator": f"{language} · {'used' if measure == 'Used' else 'wanted next year'}",
                    "Respondents": int(figures[language][measure]),
                    "Base": figures["paired"],
                    "Share (%)": figures[language][f"{measure} (%)"],
                })
        rows.append({"Region": label, "Indicator": "Uses AI tools at work", "Respondents": figures["ai_users"],
                     "Base": figures["ai_answered"], "Share (%)": figures["ai_share"]})
    return pd.DataFrame(rows)


def axis_figures(survey):
    """The key figure of each axis page, for professionals in France (all respondents for learning)."""
    france = population(survey, "France")
    figures = {}

    counts, paired = language_adoption_counts(france)
    rust = counts.get(OPTION, {"Used last year": 0, "No reported past-year use": 0})
    total = sum(rust.values())
    new = rust["No reported past-year use"]
    figures["adoption"] = (f"{100 * new / total:.0f}%" if total else "n/a",
                           f"of the {total:,} who want {OPTION} next year did not use it last year "
                           f"({paired:,} answered both questions)")

    table, n_users, _ = database_choices.second_database(france, "PostgreSQL")
    picks = table.loc[table["Recommended"]] if len(table) else table
    if len(picks):
        best = picks.iloc[0]
        figures["databases"] = (f"×{best['Lift']:.1f}",
                                f"lift of {best['Technology']} among {n_users:,} PostgreSQL users: "
                                f"recommended lab partners are {' and '.join(picks['Technology'])}")
    else:
        figures["databases"] = ("none", f"no database meets the lab rule next to PostgreSQL ({n_users:,} users)")

    platforms, n = industrialisation.platform_use_vs_desire(france, "Containers and orchestration")
    docker = _language_row(platforms, "Docker / Docker Compose")
    figures["industrialisation"] = (f"{docker['Used (%)']:.0f}%",
                                    f"used Docker in the past year ({n:,} answered both questions)")

    checks, n_checks = ai.verification(france)
    as_is = checks.set_index("Technology")["Share (%)"].get("Use as-is", 0.0) if len(checks) else 0.0
    figures["ai"] = (f"{as_is:.0f}%", f"use AI answers as-is, without checking them ({n_checks:,} answered)")

    everyone = population(survey, "France", professionals_only=False)
    long, n_young, _ = learning.channels_by_age(everyone)
    school = long.set_index(["Age group", "Channel"])["Share (%)"].get(
        (learning.YOUNG_GROUP, "School (university, college)"), 0.0)
    figures["learning"] = (f"{school:.0f}%", f"of {n_young:,} respondents aged 18-24 learned to code at school "
                                             "in the past year (all respondents, not only professionals)")
    return figures


def conclusion(survey):
    """One sentence for the end of the home page, computed from professionals in France."""
    figures = kpis(population(survey, "France"))
    sql, python, rust = figures["SQL"], figures["Python"], figures[OPTION]
    return (
        f"Among {figures['paired']:,} respondents (professional developers in France) who answered both language questions, "
        f"{sql['Used (%)']:.0f}% used SQL and {python['Used (%)']:.0f}% used Python, while {OPTION} is wanted by "
        f"{rust['Wanted (%)']:.0f}% but used by {rust['Used (%)']:.0f}%: keep the core and open the {OPTION} option."
    )
