"""Tests for analysis/ai.py. Expected values are worked out by hand."""
import pandas as pd
import pytest

from analysis.ai import (
    ALL_TOOLS,
    NO_AI,
    TRUST_LEVELS,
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

CODING, CHAT = "AI coding assistants or coding agents", "General-purpose AI chat tools"
TESTS, FAMILIAR = "Writing or improving tests", "Generating code in a familiar area"
EMAILS = "Writing emails, messages, summaries, or other communication"


@pytest.fixture
def group():
    # Answered AISelect: a, b, c, e, f. AI users: a, b, e.
    # Answered the workflow grid (any of its five columns): a, b, c, e, f.
    return pd.DataFrame({
        "ResponseId": list("abcdef"),
        "AISelect": [f"{CODING};{CHAT}", CHAT, NO_AI, None, CODING, NO_AI],
        "YearsCode": ["3", "12", "25", None, "7", "x"],
        "AIWorkCurrentlyUse": [f"{TESTS};{FAMILIAR}", TESTS, None, None, None, None],
        "AIWorkExpectMore": [None, None, None, None, TESTS, None],
        "AIWorkExpectLess": [None] * 6,
        "AIWorkDoNotPlanToUse": [None, EMAILS, f"{TESTS};{EMAILS}", None, None, None],
        "AIWorkNotInWorkflow": [None, None, None, None, None, "Product, UX, or visual design"],
        "AITrust": [TRUST_LEVELS[2], TRUST_LEVELS[0], "Not sure / I do not use AI tools", TRUST_LEVELS[4],
                    TRUST_LEVELS[2], TRUST_LEVELS[1]],
        "LLMHaveWorkedWith": ["Anthropic;OpenAI", "OpenAI", None, None, None, None],
        "AIWorkNext": ["Run it locally", "Use as-is;Run it locally", "I do not use AI tools.", None, None, None],
    }, dtype="string").set_index("ResponseId")


def test_no_ai_answer_uses_a_typographic_apostrophe():
    assert NO_AI == "I don’t use AI tools"


def test_tools_and_filters(group):
    assert tool_options(group) == [ALL_TOOLS, CODING, CHAT]  # ties sorted by name, "don't use" left out
    assert list(by_tool(group, CHAT).index) == ["a", "b"]
    assert by_tool(group, "AI agents or automated workflows").empty
    assert by_tool(group, ALL_TOOLS) is group
    assert list(by_years(group, "Under 5 years").index) == ["a"]
    assert list(by_years(group, "All coding experience").index) == list("abcdef")


def test_ai_use_share(group):
    users, answered, share = ai_use_share(group)
    assert (users, answered, share) == (3, 5, 60)
    assert ai_use_share(group.iloc[:0]) == (0, 0, 0.0)


def test_task_balance(group):
    table, n = task_balance(group)
    assert n == 5  # e only answered "expect more", f only "not in my workflow": both count in the base
    rows = table.set_index("Task")
    assert rows.loc[TESTS, ["Use", "Refuse"]].tolist() == [2, 1]
    assert rows.loc[TESTS, "Use (%)"] == 40 and rows.loc[TESTS, "Refuse (%)"] == 20
    assert rows.loc[EMAILS, "Balance (points)"] == -40
    assert "Product, UX, or visual design" not in rows.index
    assert table["Task"].tolist() == [FAMILIAR, TESTS, EMAILS]  # tie at +20 sorted by name


def test_trust_by_years(group):
    long, n = trust_by_years(group)
    assert n == 3  # c is "not sure", d has no YearsCode, f an invalid one
    share = long.set_index(["Experience", "Trust"])["Share (%)"]
    assert share["Under 5 years", TRUST_LEVELS[2]] == 100
    assert share["10 to 19 years", TRUST_LEVELS[0]] == 100
    assert share["20 years or more"].sum() == 0  # empty band, no division by zero
    sums = long.groupby("Experience")["Share (%)"].sum()
    assert sums[["Under 5 years", "5 to 9 years", "10 to 19 years"]].tolist() == [100, 100, 100]
    assert len(long) == 4 * len(TRUST_LEVELS)


def test_llm_vendors_and_verification(group):
    table, n = llm_vendors(group)
    assert n == 2 and table["Technology"].tolist() == ["OpenAI", "Anthropic"]
    assert table["Share (%)"].tolist() == [100, 50]
    checks, n = verification(group)
    assert n == 3
    assert checks.set_index("Technology")["Share (%)"]["Use as-is"] == pytest.approx(100 / 3)


def test_conclusion(group):
    text = conclusion(group)
    assert text.startswith("60% of 5 respondents use AI tools at work")
    assert "“writing or improving tests” (40% of 5)" in text
    assert f"“{EMAILS.lower()}” (40%)" in text
    assert "only 33% of 3 use AI answers as-is" in text
    assert conclusion(group.iloc[:0]).startswith("Too few respondents")
