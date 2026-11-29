"""Tests for the shared population filters and helpers in logic.py."""
import math

import pandas as pd
import pytest

import logic
from logic import (
    band_labels,
    country_options,
    in_band,
    option_matrix,
    option_ranking,
    paired_use_vs_desire,
    population,
    selections,
    usage_and_retention,
)


def test_population_regions_and_single_country(survey):
    assert list(population(survey, "France").index) == list("abcdefg")
    assert list(population(survey, "Outside France").index) == ["h"]
    assert list(population(survey, "All countries").index) == list("abcdefgh")
    assert list(population(survey, "Canada").index) == ["h"]
    assert population(survey, "Japan").empty


def test_population_can_keep_every_respondent(survey):
    assert list(population(survey, "France", professionals_only=False).index) == list("abcdefgi")


def test_population_experience_bands_exclude_blank_and_invalid(survey):
    assert list(population(survey, "France", "Under 5 years").index) == ["a", "f"]
    assert list(population(survey, "France", "5 to 9 years").index) == ["d"]
    assert list(population(survey, "France", "10 to 19 years").index) == ["b"]
    assert list(population(survey, "France", "20 years or more").index) == ["e"]
    assert len(population(survey, "France", "All experience levels")) == 7


def test_in_band_and_band_labels():
    values = pd.Series(["0", "4", "5", "20", None, "x"], dtype="string")
    assert in_band(values, (0, 5)).tolist() == [True, True, False, False, False, False]
    assert in_band(values, (None, None)).all()
    labels = band_labels(values, {"All": (None, None), "Young": (0, 5), "Old": (5, None)})
    assert labels.tolist()[:4] == ["Young", "Young", "Old", "Old"]
    assert labels.isna().tolist()[4:] == [True, True]


def test_country_options_lists_regions_then_largest_countries(survey):
    assert country_options(survey) == ["France", "Outside France", "All countries", "Canada"]
    assert country_options(survey, top=0) == logic.REGIONS


def test_selections_one_row_per_respondent_and_option():
    group = pd.DataFrame(
        {"ResponseId": ["a", "b"], "X": ["SQL; SQL;Python;", None]}, dtype="string"
    ).set_index("ResponseId")
    votes = selections(group, "X")
    assert votes.to_dict("list") == {"ResponseId": ["a", "a"], "Technology": ["SQL", "Python"]}


def test_option_matrix_keeps_other_only_respondents(france):
    used = option_matrix(france, "DatabasesHaveWorkedWith")
    assert list(used.index) == list("abcdeg")  # f skipped, g chose only "Other"
    assert sorted(used.columns) == ["MySQL", "PostgreSQL", "Redis", "SQLite"]
    assert not used.loc["g"].any()


def test_option_ranking(france):
    table, n = option_ranking(france, "DatabasesHaveWorkedWith")
    assert n == 6
    assert table.iloc[0].tolist() == ["PostgreSQL", 3, 50.0]
    assert "Other, please specify" not in table["Technology"].tolist()


def test_paired_use_vs_desire_uses_the_same_respondents(france):
    table, n = paired_use_vs_desire(france, "Languages")
    assert n == 3  # a, b, e answered both questions
    rows = table.set_index("Technology")
    assert rows.loc["Rust", "Used"] == 1 and rows.loc["Rust", "Wanted"] == 3
    assert rows.loc["Rust", "Gap (points)"] == pytest.approx(200 / 3)
    assert rows.loc["SQL", "Used (%)"] == pytest.approx(200 / 3)
    assert "Go" not in rows.index  # f wanted Go but did not answer the past-year question
    assert table["Technology"].tolist()[0] == "SQL"


def test_usage_and_retention(france):
    table, n = usage_and_retention(france, "Databases")
    assert n == 6
    rows = table.set_index("Technology")
    assert table["Technology"].tolist() == ["PostgreSQL", "Redis", "MySQL", "SQLite"]
    assert rows.loc["PostgreSQL", "Usage (%)"] == 50
    # b used PostgreSQL but skipped the next-year question: left out of the retention base.
    assert rows.loc["PostgreSQL", "Users who answered next year"] == 2
    assert rows.loc["PostgreSQL", "Retention (%)"] == 100
    assert rows.loc["Redis", "Retention (%)"] == pytest.approx(100 / 3)
    assert math.isnan(rows.loc["SQLite", "Retention (%)"])
    assert "DuckDB" not in rows.index  # wanted only, never used
    assert usage_and_retention(france, "Databases", min_users=3)[0]["Technology"].tolist() == ["PostgreSQL", "Redis"]
    empty, n = usage_and_retention(france.iloc[:0], "Databases")
    assert empty.empty and n == 0
