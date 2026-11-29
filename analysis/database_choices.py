"""Database choices axis: usage and retention, a second database for a lab, co-usage."""
import pandas as pd

from logic import option_matrix, usage_and_retention

PREFIX = "Databases"
# Rule for recommending a second database for a lab.
MIN_CO_USERS = 30
MIN_LIFT = 1.2


def database_users(group):
    """Boolean matrix: respondents who answered the past-year database question × named databases."""
    return option_matrix(group, PREFIX + "HaveWorkedWith")


def database_retention(group, min_users=0):
    """Users, usage, retained users and retention per database (see logic.usage_and_retention)."""
    return usage_and_retention(group, PREFIX, min_users)


def second_database(group, start, min_users=0):
    """Candidates for a second lab database next to `start`.

    Lift = share among `start` users / share among respondents who did not use `start`.
    Recommended when at least MIN_CO_USERS `start` users also use it and lift >= MIN_LIFT.
    Returns the table, the number of `start` users and the number of non-users.
    """
    used = database_users(group)
    columns = ["Technology", "Co-users", "Share of users (%)", "Share of non-users (%)", "Lift", "Recommended"]
    if start not in used.columns:
        return pd.DataFrame(columns=columns), 0, len(used)
    is_user = used[start]
    users, others = used.loc[is_user], used.loc[~is_user]
    co_users = users.sum().drop(start)
    share_users = 100 * co_users / len(users)
    share_others = 100 * others.sum().drop(start) / len(others) if len(others) else share_users * float("nan")
    table = pd.DataFrame({
        "Technology": co_users.index,
        "Co-users": co_users.to_numpy(dtype=int),
        "Share of users (%)": share_users.to_numpy(dtype=float),
        "Share of non-users (%)": share_others.to_numpy(dtype=float),
    })
    # A database nobody outside the group uses gets an infinite lift; no non-users gives NaN.
    table["Lift"] = table["Share of users (%)"] / table["Share of non-users (%)"]
    table["Recommended"] = table["Co-users"].ge(MIN_CO_USERS) & table["Lift"].ge(MIN_LIFT)
    table = table.loc[table["Co-users"].gt(0) & table["Co-users"].ge(min_users), columns]
    table = table.sort_values(["Recommended", "Lift", "Technology"], ascending=[False, False, True], ignore_index=True)
    return table, len(users), len(others)


def co_usage(group, min_users=0, limit=15):
    """Pairs of databases used by the same respondent in the past year.

    Share (%) = respondents using both / users of the row database (diagonal left out).
    Keeps at most `limit` databases with at least `min_users` users. Returns the long
    table, the database order for the axes, and the number of respondents who answered.
    """
    used = database_users(group)
    counts = used.sum().sort_index()
    counts = counts.loc[counts.ge(max(min_users, 1))].sort_values(ascending=False, kind="stable")
    order = list(counts.index[:limit])
    if not order:
        return pd.DataFrame(columns=["Database", "Also uses", "Co-users", "Share (%)"]), order, len(used)
    matrix = used[order].astype(int)
    pairs = matrix.T @ matrix
    share = 100 * pairs.div(counts[order], axis=0)
    long = pd.DataFrame({
        "Database": [row for row in order for _ in order],
        "Also uses": [column for _ in order for column in order],
        "Co-users": pairs.to_numpy().ravel().astype(int),
        "Share (%)": share.to_numpy().ravel().astype(float),
    })
    long = long.loc[long["Database"].ne(long["Also uses"])].reset_index(drop=True)
    return long, order, len(used)


def conclusion(group, start):
    """One sentence for the end of the page, computed from the current population."""
    retention, answered = database_retention(group)
    if retention.empty:
        return "No respondent in this population named a database, so no conclusion can be drawn."
    top = retention.iloc[0]
    table, n_users, _ = second_database(group, start)
    picks = table.loc[table["Recommended"], "Technology"].tolist() if len(table) else []
    if picks:
        lab = (f"{' and '.join(picks)} {'is the best second database' if len(picks) == 1 else 'are the best second databases'}"
               f" for a {start} lab")
    else:
        lab = f"no database meets the lab rule next to {start} ({n_users} {start} users)"
    return (
        f"Among {answered:,} respondents, {top['Technology']} is the most used database "
        f"({top['Usage (%)']:.0f}%, {top['Retention (%)']:.0f}% of its users want to keep it), and {lab}."
    )
