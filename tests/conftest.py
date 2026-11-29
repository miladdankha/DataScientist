"""A small hand-built survey shared by the tests. Expected values are worked out by hand."""
import pandas as pd
import pytest

from logic import PROFESSIONAL

OCCASIONAL = "I create code occasionally"


@pytest.fixture
def survey():
    # Professionals in France: a-g. h lives in Canada. i is French but not a professional.
    # Answered the past-year database question: a, b, c, d, e, g. PostgreSQL users: a, b, c.
    return pd.DataFrame({
        "ResponseId": list("abcdefghi"),
        "Country": ["France"] * 7 + ["Canada", "France"],
        "CodeMain": [PROFESSIONAL] * 8 + [OCCASIONAL],
        "WorkExp": ["3", "12", None, "5", "25", "0", "not a number", "4", "1"],
        "DatabasesHaveWorkedWith": [
            "PostgreSQL;Redis",
            "PostgreSQL;SQLite",
            "PostgreSQL;Redis;Other, please specify",
            "MySQL",
            "MySQL;Redis",
            None,
            "Other, please specify",
            "PostgreSQL",
            "PostgreSQL",
        ],
        "DatabasesWantToWorkWith": [
            "PostgreSQL",
            None,
            "PostgreSQL;Redis;DuckDB",
            "MySQL",
            "SQLite",
            "Redis",
            None,
            None,
            None,
        ],
        # Paired language answers (both questions): a, b, e.
        "LanguagesHaveWorkedWith": ["SQL;Python", "SQL", "Python", None, "Rust", None, None, "C", "C"],
        "LanguagesWantToWorkWith": ["Rust", "Rust;SQL", None, None, "Rust", "Go", None, None, None],
    }, dtype="string").set_index("ResponseId")


@pytest.fixture
def france(survey):
    from logic import population

    return population(survey, "France")
