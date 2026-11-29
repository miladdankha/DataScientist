"""Tests for analysis/home.py, on the survey in conftest.py plus a few AI answers."""
import pandas as pd
import pytest

from analysis.ai import NO_AI
from analysis.home import FRANCE, REST, axis_figures, conclusion, kpis, region_comparison
from logic import population


@pytest.fixture
def full(survey):
    """conftest's survey with every column the home page reads."""
    data = survey.copy()
    data["AISelect"] = pd.array(["General-purpose AI chat tools", NO_AI, None, None, "General-purpose AI chat tools",
                                 None, None, NO_AI, None], dtype="string")
    data["CloudPlatHaveWorkedWith"] = pd.array(["Docker / Docker Compose", "npm", None, None, None, None, None,
                                                None, None], dtype="string")
    data["CloudPlatWantToWorkWith"] = pd.array(["Docker / Docker Compose", "npm", None, None, None, None, None,
                                                None, None], dtype="string")
    data["AIWorkNext"] = pd.array(["Use as-is", "Run it locally", None, None, None, None, None, None, None],
                                  dtype="string")
    data["Age"] = pd.array(["18-24 years old"] * 3 + ["25-34 years old"] * 6, dtype="string")
    data["LearnCodeHow"] = pd.array(["School (i.e., university, college, etc)", "Blogs or podcasts", None,
                                     "Blogs or podcasts", None, None, None, None, None], dtype="string")
    return data


def test_kpis_use_the_same_respondents(full):
    figures = kpis(population(full, "France"))
    assert figures["respondents"] == 7
    assert figures["paired"] == 3  # a, b, e answered both language questions
    assert figures["SQL"]["Used (%)"] == pytest.approx(200 / 3)
    assert figures["Rust"]["Gap (points)"] == pytest.approx(200 / 3)  # 100% wanted, 33% used
    assert figures["Python"]["Wanted"] == 0
    assert (figures["ai_users"], figures["ai_answered"]) == (2, 3)


def test_kpis_for_a_language_nobody_chose(full):
    figures = kpis(population(full, "France").iloc[:0])
    assert figures["Rust"] == {"Used": 0, "Used (%)": 0, "Wanted": 0, "Wanted (%)": 0, "Gap (points)": 0}
    assert figures["ai_share"] == 0


def test_region_comparison(full):
    table = region_comparison(full)
    assert set(table["Region"]) == {FRANCE, REST}
    assert len(table) == 2 * 7  # 3 languages × used/wanted + AI, per region
    share = table.set_index(["Region", "Indicator"])["Share (%)"]
    assert share[FRANCE, "Rust · wanted next year"] == 100
    assert share[REST, "Uses AI tools at work"] == 0  # h answered "I don't use AI tools"
    assert table.set_index(["Region", "Indicator"]).loc[(REST, "SQL · used"), "Base"] == 0  # h not paired


def test_axis_figures(full):
    figures = axis_figures(full)
    assert set(figures) == {"adoption", "databases", "industrialisation", "ai", "learning"}
    assert figures["adoption"][0] == "67%"  # Rust wanted by a, b, e; a and b had not used it
    assert figures["databases"][0] == "none"  # fewer than 30 co-users
    assert figures["industrialisation"][0] == "50%"  # Docker: a of a, b
    assert figures["ai"][0] == "50%"  # a uses AI answers as-is, b runs them locally
    # 18-24: a, b, c (i is not a professional but counts here; i is 25-34). a and b answered: a cited school.
    assert figures["learning"][0] == "50%"


def test_conclusion(full):
    text = conclusion(full)
    assert text.startswith("Among 3 respondents (professional developers in France) who answered both")
    assert "67% used SQL and 33% used Python, while Rust is wanted by 100% but used by 33%" in text
