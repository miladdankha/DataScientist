"""Industrialisation axis: cloud, containers, package managers, build, infrastructure as code, testing.

Columns: CloudPlatHaveWorkedWith / CloudPlatWantToWorkWith (the survey's CloudPlatAdmired is their
intersection), CodeTestHaveWorkedWith / CodeTestWantToWorkWith, Role.
"""
import pandas as pd

from logic import MIN_RESPONDENTS, option_matrix, paired_use_vs_desire, usage_and_retention

ALL_ROLES = "All roles"
# Explicit grouping of every named CloudPlat option in the 2026 survey. Each tool is in one category.
TOOL_CATEGORIES = {
    "Cloud platforms": [
        "Amazon Web Services (AWS)", "Microsoft Azure", "Google Cloud", "Cloudflare", "DigitalOcean",
        "Hetzner Cloud", "Firebase", "Vercel", "Supabase", "Netlify", "Heroku", "OVHcloud", "Fly.io",
        "Render", "Oracle Cloud Infrastructure (OCI)", "Railway", "Vultr", "Scaleway", "IBM Cloud",
    ],
    "Containers and orchestration": [
        "Docker / Docker Compose", "Kubernetes", "Podman", "Helm", "Rancher", "OpenShift",
    ],
    "Package managers": [
        "npm", "pip", "Homebrew", "uv", "pnpm", "NuGet", "Yarn", "APT", "Cargo", "Winget", "Chocolatey",
        "Composer", "Pacman", "Bun", "Poetry", "Conda", "Nix", "RubyGems / Bundler",
    ],
    "Build tools": [
        "Vite", "Make", "Maven", "CMake", "Gradle", "Webpack", "MSBuild", "Ninja", "Bazel",
    ],
    "Infrastructure as code": ["Terraform", "Ansible", "OpenTofu", "Pulumi"],
}


def by_role(group, role):
    """Respondents whose main role is `role`; everyone for ALL_ROLES."""
    return group if role == ALL_ROLES else group.loc[group["Role"].eq(role).fillna(False).astype(bool)]


def role_options(group, minimum=MIN_RESPONDENTS):
    """ALL_ROLES, then roles with at least `minimum` respondents, largest first."""
    counts = group["Role"].dropna().value_counts().sort_index().sort_values(ascending=False, kind="stable")
    return [ALL_ROLES] + counts.index[counts.ge(minimum)].tolist()


def platform_use_vs_desire(group, category):
    """Past-year and desired use of the category's tools, on respondents who answered both questions."""
    table, n = paired_use_vs_desire(group, "CloudPlat")
    table = table.loc[table["Technology"].isin(TOOL_CATEGORIES[category])].reset_index(drop=True)
    return table, n


def testing_tools(group, min_users=0):
    """Usage and admiration (retention) of code testing and reliability tools."""
    return usage_and_retention(group, "CodeTest", min_users)


def tools_by_role(group, category, min_role=MIN_RESPONDENTS, top_roles=10, top_tools=10):
    """Share of each role's respondents (who answered the past-year question) using each tool.

    Keeps roles with at least `min_role` such respondents (at most `top_roles`, largest first) and
    the category's `top_tools` most used tools. Returns the long table, role order, tool order, n.
    """
    used = option_matrix(group, "CloudPlatHaveWorkedWith")
    tools = [tool for tool in TOOL_CATEGORIES[category] if tool in used.columns]
    roles = group["Role"].reindex(used.index)
    sizes = roles.dropna().value_counts().sort_index().sort_values(ascending=False, kind="stable")
    role_order = sizes.index[sizes.ge(min_role)].tolist()[:top_roles]
    columns = ["Role", "Tool", "Users", "Respondents", "Share (%)"]
    if not role_order or not tools:
        return pd.DataFrame(columns=columns), role_order, [], len(used)
    kept = roles.isin(role_order).fillna(False).astype(bool)
    totals = used.loc[kept, tools].sum().sort_index().sort_values(ascending=False, kind="stable")
    tool_order = totals.index[:top_tools].tolist()
    counts = used.loc[kept, tool_order].groupby(roles[kept]).sum().reindex(role_order)
    long = counts.stack().rename("Users").reset_index()
    long.columns = ["Role", "Tool", "Users"]
    long["Users"] = long["Users"].astype(int)
    long["Respondents"] = long["Role"].map(sizes).astype(int)
    long["Share (%)"] = 100 * long["Users"] / long["Respondents"]
    return long[columns], role_order, tool_order, int(kept.sum())


def conclusion(group, category):
    """One sentence for the end of the page, computed from the current population."""
    platforms, n = platform_use_vs_desire(group, category)
    tests, n_tests = testing_tools(group, MIN_RESPONDENTS)
    if platforms.empty or tests.empty:
        return "Too few respondents answered the tooling questions in this population to draw a conclusion."
    top = platforms.iloc[0]
    test = tests.iloc[0]
    sentence = (
        f"Among {n:,} respondents who answered both questions, {top['Technology']} is the most used tool in "
        f"{category.lower()} ({top['Used (%)']:.0f}% used it, {top['Wanted (%)']:.0f}% want it next year)"
    )
    established = platforms.loc[platforms["Used"].ge(MIN_RESPONDENTS)]
    if len(established) > 1:
        best = established.sort_values(["Gap (points)", "Technology"], ascending=[False, True]).iloc[0]
        gap = best["Gap (points)"]
        if abs(gap) < 0.5:  # would print as "-0" or "+0" points
            trend, detail = "keeps about the same share", ""
        else:
            trend = "gains" if gap > 0 else "loses the least"
            detail = f" ({gap:+.0f} points)"
        sentence += (
            f", {best['Technology']} {trend} between use and desire among tools with at least "
            f"{MIN_RESPONDENTS} users{detail}"
        )
    return sentence + f", and {test['Technology']} leads testing tools ({test['Usage (%)']:.0f}% of {n_tests:,})."
