"""Tests for analysis/industrialisation.py. Expected values are worked out by hand."""
import pandas as pd
import pytest

import analysis.industrialisation as ind
from analysis.industrialisation import (
    ALL_ROLES,
    TOOL_CATEGORIES,
    by_role,
    conclusion,
    platform_use_vs_desire,
    role_options,
    tools_by_role,
)

DOCKER, K8S = "Docker / Docker Compose", "Kubernetes"
BACKEND = "Developer, back-end"


@pytest.fixture
def group():
    # Paired CloudPlat answers (both questions): a, b, d, f.
    return pd.DataFrame({
        "ResponseId": list("abcdef"),
        "Role": [BACKEND, BACKEND, BACKEND, "Student", "Student", None],
        "CloudPlatHaveWorkedWith": [f"{DOCKER};npm", DOCKER, f"{K8S};Other, please specify", "npm", None,
                                    f"{DOCKER};Terraform"],
        "CloudPlatWantToWorkWith": [f"{DOCKER};{K8S}", K8S, None, "npm", DOCKER, "Terraform"],
        "CodeTestHaveWorkedWith": ["pytest;Jest", "pytest", "Jest", None, None, None],
        "CodeTestWantToWorkWith": ["pytest", None, "Jest", None, None, None],
    }, dtype="string").set_index("ResponseId")


def test_categories_are_disjoint():
    tools = [tool for category in TOOL_CATEGORIES.values() for tool in category]
    assert len(tools) == len(set(tools))


def test_roles(group):
    assert role_options(group, minimum=2) == [ALL_ROLES, BACKEND, "Student"]
    assert role_options(group, minimum=3) == [ALL_ROLES, BACKEND]
    assert list(by_role(group, BACKEND).index) == list("abc")
    assert by_role(group, ALL_ROLES) is group


def test_platform_use_vs_desire_on_paired_respondents(group):
    table, n = platform_use_vs_desire(group, "Containers and orchestration")
    assert n == 4
    assert table["Technology"].tolist() == [DOCKER, K8S]
    rows = table.set_index("Technology")
    assert rows.loc[DOCKER, "Used (%)"] == 75 and rows.loc[DOCKER, "Wanted (%)"] == 25  # e is not paired
    assert rows.loc[K8S, "Used"] == 0 and rows.loc[K8S, "Wanted (%)"] == 50  # c is not paired
    packages, _ = platform_use_vs_desire(group, "Package managers")
    assert packages["Technology"].tolist() == ["npm"]


def test_testing_tools_usage_and_admiration(group):
    table, n = ind.testing_tools(group)
    assert n == 3
    rows = table.set_index("Technology")
    assert rows.loc["pytest", "Usage (%)"] == pytest.approx(200 / 3)
    assert rows.loc["pytest", "Users who answered next year"] == 1  # b skipped the next-year question
    assert rows.loc["pytest", "Retention (%)"] == 100
    assert rows.loc["Jest", "Retention (%)"] == 50
    assert ind.testing_tools(group, min_users=3)[0].empty


def test_tools_by_role(group):
    long, roles, tools, n = tools_by_role(group, "Containers and orchestration", min_role=2)
    assert roles == [BACKEND]  # d is the only Student who answered
    assert tools == [DOCKER, K8S]
    assert n == 3
    share = long.set_index(["Role", "Tool"])["Share (%)"]
    assert share[BACKEND, DOCKER] == pytest.approx(200 / 3)
    assert share[BACKEND, K8S] == pytest.approx(100 / 3)
    long, roles, _, n = tools_by_role(group, "Containers and orchestration", min_role=1)
    assert roles == [BACKEND, "Student"] and n == 4
    assert long.set_index(["Role", "Tool"]).loc[("Student", DOCKER), "Users"] == 0
    empty, roles, tools, _ = tools_by_role(group, "Containers and orchestration", min_role=10)
    assert empty.empty and roles == [] and tools == []


def test_conclusion(group, monkeypatch):
    assert conclusion(group, "Containers and orchestration").startswith("Too few respondents")
    monkeypatch.setattr(ind, "MIN_RESPONDENTS", 1)
    text = conclusion(group, "Containers and orchestration")
    assert text.startswith(f"Among 4 respondents who answered both questions, {DOCKER} is the most used tool")
    assert "(75% used it, 25% want it next year)" in text
    assert text.endswith("and Jest leads testing tools (67% of 3).")  # tie with pytest, sorted by name
    text = conclusion(group, "Package managers")
    assert "npm" in text and "gains" not in text  # a single established tool: no comparison


@pytest.mark.parametrize("gap, expected", [(-0.4, "keeps about the same share"), (0.4, "keeps about the same share"),
                                           (2.0, "gains"), (-3.0, "loses the least")])
def test_conclusion_rounding(group, monkeypatch, gap, expected):
    table = pd.DataFrame({"Technology": ["A", "B"], "Used": [10, 10], "Used (%)": [60.0, 30.0],
                          "Wanted (%)": [50.0, 30.0], "Gap (points)": [-10.0, gap]})
    tests = pd.DataFrame({"Technology": ["pytest"], "Usage (%)": [90.0]})
    monkeypatch.setattr(ind, "MIN_RESPONDENTS", 1)
    monkeypatch.setattr(ind, "platform_use_vs_desire", lambda g, c: (table, 100))
    monkeypatch.setattr(ind, "testing_tools", lambda g, m=0: (tests, 100))
    text = conclusion(group, "Containers and orchestration")
    assert f"B {expected}" in text
    assert "-0 points" not in text and "+0 points" not in text


def test_empty_population(group):
    empty = group.iloc[0:0]
    assert conclusion(empty, "Containers and orchestration").startswith("Too few respondents")
    table, n = platform_use_vs_desire(empty, "Containers and orchestration")
    assert n == 0 and table.empty


def test_testing_tools_minimum_hides_small_tools(group):
    table, _ = ind.testing_tools(group, min_users=1_000)
    assert table.empty
