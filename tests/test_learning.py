"""Tests for analysis/learning.py. Expected values are worked out by hand."""
import pandas as pd
import pytest

from analysis.learning import (
    ALL_AGES,
    ALL_DEGREES,
    CHANNELS,
    DEGREES,
    OTHER_AGES,
    YOUNG_GROUP,
    age_options,
    by_age,
    by_degree,
    channel_shares,
    channels_by_age,
    code_and_ai,
    conclusion,
    degree_options,
    new_skill_by_degree,
)

BACHELOR = "Bachelor's degree (B.A., B.S., B.Eng., etc.)"
MASTER = "Master's degree (M.A., M.S., M.Eng., MBA, etc.)"
SECONDARY = "Secondary school (e.g. American high school, German Realschule or Gymnasium, etc.)"
DOCS = "Technical documentation (is generated for/by the tool or system)"
SCHOOL = "School (i.e., university, college, etc)"


@pytest.fixture
def group():
    # 18-24: a, b, h. Other stated ages: c, d, g. e prefers not to say, f gave no age.
    return pd.DataFrame({
        "ResponseId": list("abcdefgh"),
        "Age": ["18-24 years old", "18-24 years old", "25-34 years old", "35-44 years old",
                "Prefer not to say", None, "Under 18 years old", "18-24 years old"],
        "Education": [BACHELOR, MASTER, MASTER, "Other, please specify", BACHELOR, None, SECONDARY, MASTER],
        "LearnCodeHow": [f"{SCHOOL};{DOCS}", DOCS, "Coding bootcamp;Other, please specify", DOCS, SCHOOL,
                         "Coding bootcamp", None, None],
        "LearnAIHow": ["AI CodeGen tools or AI-enabled apps", "Coding Bootcamp", "AI CodeGen tools or AI-enabled apps",
                       None, None, None, None, None],
        "LearnCode": ["Yes", "No", "Yes", "Yes", "No", None, "Yes", "No"],
        "LearnAI": ["Yes, on my own", "No", "Yes, at work", None, "Yes, both on my own and at work", None, "No", None],
    }, dtype="string").set_index("ResponseId")


def test_options_and_filters(group):
    assert age_options()[0] == ALL_AGES and "Prefer not to say" not in age_options()
    assert degree_options() == [ALL_DEGREES] + list(DEGREES.values())
    assert list(by_age(group, "18-24 years old").index) == ["a", "b", "h"]
    assert list(by_degree(group, "Master's degree").index) == ["b", "c", "h"]
    assert by_age(group, ALL_AGES) is group and by_degree(group, ALL_DEGREES) is group


def test_channel_harmonization():
    assert CHANNELS["Coding bootcamp"] == CHANNELS["Coding Bootcamp"]
    assert CHANNELS["AI codegen tools or AI-enabled apps"] == CHANNELS["AI CodeGen tools or AI-enabled apps"]
    assert CHANNELS[SCHOOL] == CHANNELS["School (i.e., University, College, etc)"]


def test_channel_shares(group):
    table, n = channel_shares(group, "LearnAIHow")
    assert n == 3
    assert table["Channel"].tolist() == ["AI code generation tools or AI apps", "Coding bootcamp"]
    assert table["Share (%)"].tolist() == pytest.approx([200 / 3, 100 / 3])


def test_channels_by_age(group):
    long, n_young, n_others = channels_by_age(group)
    assert (n_young, n_others) == (2, 2)  # h and g did not answer; e and f have no stated age
    share = long.set_index(["Age group", "Channel"])["Share (%)"]
    assert share[YOUNG_GROUP, "Technical documentation"] == 100
    assert share[YOUNG_GROUP, "School (university, college)"] == 50
    assert share[OTHER_AGES, "Coding bootcamp"] == 50
    assert ("Other ages", "School (university, college)") not in share.index


def test_code_and_ai_each_on_its_own_base(group):
    long, n_code, n_ai = code_and_ai(group)
    assert (n_code, n_ai) == (6, 3)
    share = long.set_index(["Learning", "Channel"])["Share (%)"]
    assert share["Learning to code", "Technical documentation"] == 50
    assert share["Learning AI", "Coding bootcamp"] == pytest.approx(100 / 3)
    assert set(long["Base"]) == {6, 3}


def test_new_skill_by_degree(group):
    table = new_skill_by_degree(group).set_index(["Diploma", "Skill"])
    code, ai = "A coding skill or language", "AI programming or AI tooling"
    assert table.loc[("Bachelor's degree", code), "Share (%)"] == 50
    assert table.loc[("Master's degree", code), ["Respondents", "Base"]].tolist() == [1, 3]
    assert table.loc[("Bachelor's degree", ai), "Share (%)"] == 100  # every "Yes, ..." counts
    assert table.loc[("Master's degree", ai), "Base"] == 2  # h did not answer LearnAI
    assert table.loc[("Secondary school", ai), "Share (%)"] == 0
    assert table.loc[("Doctorate or professional degree", code), ["Base", "Share (%)"]].tolist() == [0, 0]
    assert len(table) == 2 * len(DEGREES)


def test_conclusion(group):
    text = conclusion(group)
    assert text.startswith("Among 2 respondents aged 18-24, the main way to learn to code in the past year was "
                           "technical documentation (100%)")
    assert "school was cited by 50% (versus 0% of 2 respondents of other ages)" in text
    assert text.endswith("ai code generation tools or ai apps (67% of 3).")
    assert conclusion(group.iloc[:0]).startswith("Too few respondents")
