"""Shared population and indicators for every page.

No Streamlit import here or in analysis/: every calculation is plain pandas and covered by pytest.
Axis-specific calculations live in analysis/<axis>.py and build on these helpers.
"""
import pandas as pd

PROFESSIONAL = "I create code as a primary part of my job"
OTHER = "Other, please specify"
MIN_RESPONDENTS = 30  # Below this, every figure shows a warning.
FAMILIES = {
    "Languages": "Languages",
    "Databases": "Databases",
    "Web frameworks": "WebFramework",
    "Editors and IDEs": "DevIDE",
    "Cloud and infrastructure": "CloudPlat",
}
METRICS = {"Past-year use": "HaveWorkedWith", "Desired use next year": "WantToWorkWith"}
# Columns used by the axis pages, each checked against data/survey_results_schema.csv.
AXIS_COLUMNS = [
    "WorkExp", "YearsCode", "Age", "Education", "Role",
    "AISelect", "AIWorkCurrentlyUse", "AIWorkExpectMore", "AIWorkExpectLess", "AIWorkDoNotPlanToUse",
    "AIWorkNotInWorkflow", "AITrust", "AIWorkNext", "LLMHaveWorkedWith",
    "LearnCode", "LearnCodeHow", "LearnAI", "LearnAIHow",
    "CodeTestHaveWorkedWith", "CodeTestWantToWorkWith",
]
COLUMNS = ["ResponseId", "Country", "CodeMain"] + [
    family + metric for family in FAMILIES.values() for metric in METRICS.values()
] + AXIS_COLUMNS

REGIONS = ["France", "Outside France", "All countries"]
ALL_LEVELS = "All experience levels"
# Years of professional experience (WorkExp): lower bound included, upper bound excluded.
EXPERIENCE = {
    ALL_LEVELS: (None, None),
    "Under 5 years": (0, 5),
    "5 to 9 years": (5, 10),
    "10 to 19 years": (10, 20),
    "20 years or more": (20, None),
}


def load_survey(path):
    survey = pd.read_csv(path, usecols=COLUMNS, dtype="string")
    ids = survey["ResponseId"]
    if ids.hasnans or not ids.is_unique:
        raise ValueError("Missing or duplicate respondent ID.")
    return survey.set_index("ResponseId")


def country_options(survey, top=10):
    """The three regions, then the countries with the most professional respondents."""
    professionals = survey.loc[survey["CodeMain"].eq(PROFESSIONAL).fillna(False), "Country"]
    counts = professionals.dropna().value_counts().drop(["France"], errors="ignore")
    ordered = counts.sort_index().sort_values(ascending=False, kind="stable")
    return REGIONS + list(ordered.index[:top])


def in_band(values, bounds):
    """True where a numeric answer lies in [low, high). Blank or invalid answers are outside every band
    except the open one (None, None)."""
    low, high = bounds
    mask = pd.Series(True, index=values.index)
    if low is None and high is None:
        return mask
    years = pd.to_numeric(values, errors="coerce")
    if low is not None:
        mask &= years.ge(low)
    if high is not None:
        mask &= years.lt(high)
    return mask.fillna(False).astype(bool)


def band_labels(values, bands):
    """Label of the band each numeric answer falls in; missing when it falls in none.
    The open band (None, None) is ignored."""
    labels = pd.Series(pd.NA, index=values.index, dtype="string")
    for label, bounds in bands.items():
        if bounds != (None, None):
            labels = labels.mask(in_band(values, bounds) & labels.isna(), label)
    return labels


def population(survey, region, experience=ALL_LEVELS, professionals_only=True):
    """Respondents in a region (or one country) and a professional-experience band.

    By default only professional developers; `professionals_only=False` keeps every respondent.
    """
    country = survey["Country"]
    territories = {
        "France": country.eq("France"),
        "Outside France": country.notna() & country.ne("France"),
        "All countries": country.notna(),
    }
    where = territories.get(region, country.eq(region)).fillna(False)
    if professionals_only:
        where &= survey["CodeMain"].eq(PROFESSIONAL).fillna(False)
    if experience != ALL_LEVELS:
        where &= in_band(survey["WorkExp"], EXPERIENCE[experience])
    return survey.loc[where.astype(bool)]


def selections(group, column):
    """One row per respondent and selected option (ResponseId, Technology)."""
    votes = group[column].dropna().str.split(";").explode().str.strip()
    return votes[votes.ne("")].rename("Technology").reset_index().drop_duplicates()


def option_matrix(group, column):
    """Boolean matrix: respondents who selected at least one option (including 'Other') × named options."""
    votes = selections(group, column)
    respondents = pd.Index(votes["ResponseId"].unique(), name="ResponseId")
    named = votes.loc[votes["Technology"].ne(OTHER)]
    matrix = pd.crosstab(named["ResponseId"], named["Technology"]).gt(0)
    matrix = matrix.reindex(respondents, fill_value=False)
    matrix.columns.name = None
    return matrix.astype(bool)


def ranking(group, family, metric):
    """Each respondent counts once per option. 'Other' still counts in the base."""
    return option_ranking(group, FAMILIES[family] + METRICS[metric])


def option_ranking(group, column):
    """Respondents and share per named option of a multiple-choice column, and the base."""
    votes = selections(group, column)
    n = votes["ResponseId"].nunique()
    counts = votes.loc[votes["Technology"].ne(OTHER), "Technology"].value_counts()
    table = counts.rename("Respondents").reset_index()
    table["Share (%)"] = 100 * table["Respondents"] / n if n else 0.0
    return table.sort_values(["Respondents", "Technology"], ascending=[False, True], ignore_index=True), n


def paired_use_vs_desire(group, prefix):
    """Past-year and desired shares on the same respondents: those who answered both questions.

    Gap (points) = Wanted (%) - Used (%). Returns the table and the number of paired respondents.
    """
    used = option_matrix(group, prefix + "HaveWorkedWith")
    wanted = option_matrix(group, prefix + "WantToWorkWith")
    paired = used.index.intersection(wanted.index)
    names = used.columns.union(wanted.columns)
    used = used.reindex(index=paired, columns=names, fill_value=False)
    wanted = wanted.reindex(index=paired, columns=names, fill_value=False)
    n = len(paired)
    table = pd.DataFrame({
        "Technology": names,
        "Used": used.sum().to_numpy(dtype=int),
        "Wanted": wanted.sum().to_numpy(dtype=int),
    })
    table["Used (%)"] = 100 * table["Used"] / n if n else 0.0
    table["Wanted (%)"] = 100 * table["Wanted"] / n if n else 0.0
    table["Gap (points)"] = table["Wanted (%)"] - table["Used (%)"]
    table = table.loc[table["Used"].add(table["Wanted"]).gt(0),
                      ["Technology", "Used", "Used (%)", "Wanted", "Wanted (%)", "Gap (points)"]]
    return table.sort_values(["Used", "Technology"], ascending=[False, True], ignore_index=True), n


def usage_and_retention(group, prefix, min_users=0):
    """Usage and retention (the survey's 'admired' rate) per option of a used/wanted question pair.

    Usage (%) = users / respondents who answered the past-year question.
    Retention (%) = users who also want it next year / users who answered the next-year question.
    The survey's <prefix>Admired column is exactly this intersection of used and wanted.
    """
    used = option_matrix(group, prefix + "HaveWorkedWith")
    wanted = option_matrix(group, prefix + "WantToWorkWith")
    n = len(used)
    answered_next = used.index.isin(wanted.index)
    wanted = wanted.reindex(index=used.index, columns=used.columns, fill_value=False)
    users = used.sum()
    table = pd.DataFrame({
        "Technology": used.columns,
        "Users": users.to_numpy(dtype=int),
        "Usage (%)": (100 * users / n).to_numpy(dtype=float) if n else 0.0,
        "Users who answered next year": used.loc[answered_next].sum().to_numpy(dtype=int),
        "Retained": (used & wanted).sum().to_numpy(dtype=int),
    })
    base = table["Users who answered next year"]
    table["Retention (%)"] = (100 * table["Retained"] / base.where(base.gt(0))).astype(float)
    table = table.loc[table["Users"].ge(min_users)]
    return table.sort_values(["Users", "Technology"], ascending=[False, True], ignore_index=True), n


def language_adoption_counts(group):
    """Split interest in each language by past use among paired responses."""
    columns = ["LanguagesHaveWorkedWith", "LanguagesWantToWorkWith"]
    counts = {}
    paired = 0
    for past, desired in group[columns].dropna().itertuples(index=False, name=None):
        used = {item.strip() for item in past.split(";") if item.strip()}
        wanted = {item.strip() for item in desired.split(";") if item.strip()}
        if not used or not wanted:
            continue
        paired += 1
        for language in wanted - {"Other, please specify"}:
            row = counts.setdefault(language, {"Used last year": 0, "No reported past-year use": 0})
            row["Used last year" if language in used else "No reported past-year use"] += 1
    return counts, paired
