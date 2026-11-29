"""Tests for analysis/database_choices.py, on the survey in conftest.py."""
import math

import pytest

import analysis.database_choices as db
from analysis.database_choices import co_usage, conclusion, database_retention, database_users, second_database


def test_database_users_and_retention(france):
    assert database_users(france)["PostgreSQL"].sum() == 3
    table, n = database_retention(france)
    assert n == 6
    assert table.set_index("Technology").loc["MySQL", "Retention (%)"] == 50


def test_second_database_lift(france):
    table, n_users, n_others = second_database(france, "PostgreSQL")
    assert (n_users, n_others) == (3, 3)
    rows = table.set_index("Technology")
    assert "MySQL" not in rows.index  # no PostgreSQL user reported it
    assert rows.loc["Redis", "Co-users"] == 2
    assert rows.loc["Redis", "Share of users (%)"] == pytest.approx(200 / 3)
    assert rows.loc["Redis", "Share of non-users (%)"] == pytest.approx(100 / 3)
    assert rows.loc["Redis", "Lift"] == pytest.approx(2.0)
    assert math.isinf(rows.loc["SQLite", "Lift"])  # no non-user reported SQLite
    assert not table["Recommended"].any()  # fewer than 30 co-users


def test_second_database_recommendation_rule(france, monkeypatch):
    monkeypatch.setattr(db, "MIN_CO_USERS", 2)
    table, _, _ = second_database(france, "PostgreSQL")
    rows = table.set_index("Technology")
    assert rows.loc["Redis", "Recommended"]  # 2 co-users, lift 2.0
    assert not rows.loc["SQLite", "Recommended"]  # 1 co-user
    assert table.iloc[0]["Technology"] == "Redis"  # recommended first
    monkeypatch.setattr(db, "MIN_LIFT", 2.5)
    assert not second_database(france, "PostgreSQL")[0]["Recommended"].any()


def test_second_database_minimum_users_and_unknown_start(france):
    table, _, _ = second_database(france, "PostgreSQL", min_users=2)
    assert table["Technology"].tolist() == ["Redis"]
    empty, n_users, n_others = second_database(france, "Oracle")
    assert empty.empty and (n_users, n_others) == (0, 6)


def test_co_usage(france):
    pairs, order, n = co_usage(france, min_users=2)
    assert n == 6
    assert order == ["PostgreSQL", "Redis", "MySQL"]  # SQLite has a single user
    assert len(pairs) == 6  # 3 × 3 cells without the diagonal
    share = pairs.set_index(["Database", "Also uses"])["Share (%)"]
    assert share["PostgreSQL", "Redis"] == pytest.approx(200 / 3)
    assert share["MySQL", "Redis"] == 50  # the matrix is not symmetric
    assert share["Redis", "MySQL"] == pytest.approx(100 / 3)
    assert share["PostgreSQL", "MySQL"] == 0


def test_co_usage_limit_and_empty_group(france):
    assert co_usage(france, limit=2)[1] == ["PostgreSQL", "Redis"]
    pairs, order, n = co_usage(france.iloc[:0])
    assert pairs.empty and order == [] and n == 0


def test_conclusion_is_computed(france, monkeypatch):
    text = conclusion(france, "PostgreSQL")
    assert text.startswith("Among 6 respondents, PostgreSQL is the most used database (50%, 100%")
    assert "no database meets the lab rule next to PostgreSQL (3 PostgreSQL users)" in text
    monkeypatch.setattr(db, "MIN_CO_USERS", 2)
    assert "Redis is the best second database for a PostgreSQL lab" in conclusion(france, "PostgreSQL")
    assert conclusion(france.iloc[:0], "PostgreSQL").startswith("No respondent")
