# Dashboard architecture

The dashboard answers one question for a French engineering school reviewing its curriculum (Technologies theme): what should students learn next year? Its fixed message to the sponsor is **keep the SQL and Python core, and open a Rust option**.

It uses the 2026 Stack Overflow Developer Survey only. The 2025 survey is not used, so no question or answer harmonization across years is needed. Every column used was checked against `data/survey_results_schema.csv`.

## Rules every page follows

- Respondents are volunteers who answered an online survey. Every page shows this in a banner; no share is written as a share of all developers.
- Every figure states its population (who, country), the year 2026 and its number of respondents, and shows a warning below 30 respondents (`MIN_RESPONDENTS`).
- Every page opens with its question for the school and ends with a one-sentence conclusion computed from the data.
- Every calculation lives in `logic.py` or `analysis/<axis>.py`, without any Streamlit import, and is tested with pytest. Views only display.
- The survey is loaded once with `st.cache_data`. Data files stay in `data/`, which is in `.gitignore`.

## Features

One page per axis (five axes) plus the home page.

| Page | Question for the school | Figures | Own filters |
|---|---|---|---|
| Home | What should the school change next year? | The fixed message; 4 KPIs (respondents in France, SQL and Python use, Rust wanted minus used on the same respondents, AI use at work); languages used → wanted (dumbbell); one card per axis with its key figure and a link; France versus the rest of the world; methodology. | None: fixed populations. |
| Language adoption (Milad) | Who wants a language without having used it? | Past-year use among those who want each language. | Language. |
| Database choices | Which database for a second lab? | Usage and retention; lift of each database among users of the starting database; co-usage heatmap. | Minimum users, starting database. |
| Industrialisation | Which shipping, packaging and testing tools should students practise? | Used → wanted per tool category; testing tools by usage and admiration; tools by role (heatmap). | Role, tool category, minimum respondents. |
| AI in development | What should students do with AI, and how far trust it? | Tasks handed to AI or kept (diverging bars); trust by total coding experience (100% stacked); LLM vendors; KPIs on checking AI output. | Total coding experience, AI tool. |
| How people learn to code | Where do people learn coding and AI? | Channels of 18-24 year olds versus other ages; learning to code and learning AI side by side; new skills by diploma. | Age, diploma. |

## Population filter

One shared filter in the sidebar: country of residence (France, Outside France, All countries, or one of the 10 countries with the most professional respondents) and professional experience (`WorkExp` bands). It applies to the professional developers on every axis page, with two exceptions, both stated on the page:

- **Home** always uses professional developers in France (and outside France for the comparison), because the message is fixed.
- **How people learn to code** keeps every respondent, not only professionals, and applies the country only: students and hobbyists often have no professional experience.

Professional developers answered “I create code as a primary part of my job” for `CodeMain`.

## Files and functions

| File | Functions | Responsibility |
|---|---|---|
| `get_data.py` | `fetch`, `checksum` | Downloads both public 2026 files into `data/` and keeps each only after checking its SHA-256 checksum. |
| `logic.py` | `load_survey` | Reads the columns in `COLUMNS`, checks that every `ResponseId` is present and unique, and uses it as the index. |
| | `country_options`, `population`, `in_band`, `band_labels` | Shared population filter: region or country, experience band, professionals only or everyone. |
| | `selections`, `option_matrix`, `option_ranking`, `ranking` | Multiple-choice answers: one row per respondent and option; a respondent × option matrix; counts and shares. |
| | `paired_use_vs_desire` | Past-year and desired shares on the same respondents (those who answered both questions). |
| | `usage_and_retention` | Usage and retention (the survey's “admired” rate) per option of a used/wanted question pair. |
| | `language_adoption_counts` | Milad's adoption split, unchanged. |
| `analysis/home.py` | `kpis`, `region_comparison`, `axis_figures`, `conclusion` | Home page figures. |
| `analysis/database_choices.py` | `database_users`, `database_retention`, `second_database`, `co_usage`, `conclusion` | Database axis. Recommendation rule: `MIN_CO_USERS` = 30 co-users and `MIN_LIFT` = 1.2. |
| `analysis/industrialisation.py` | `TOOL_CATEGORIES`, `role_options`, `by_role`, `platform_use_vs_desire`, `testing_tools`, `tools_by_role`, `conclusion` | Industrialisation axis. `TOOL_CATEGORIES` groups every CloudPlat option explicitly into cloud platforms, containers and orchestration, package managers, build tools and infrastructure as code. |
| `analysis/ai.py` | `tool_options`, `by_tool`, `by_years`, `ai_use_share`, `task_balance`, `trust_by_years`, `llm_vendors`, `verification`, `conclusion` | AI axis. `YEARS_CODE` bands use YearsCode; `TRUST_LEVELS` orders trust from least to most. |
| `analysis/learning.py` | `age_options`, `degree_options`, `by_age`, `by_degree`, `channel_shares`, `channels_by_age`, `code_and_ai`, `new_skill_by_degree`, `conclusion` | Learning axis. `CHANNELS` harmonizes the LearnCodeHow and LearnAIHow labels, which differ in capitalization; `DEGREES` shortens Education labels. |
| `ui.py` | `remembered`, `population_filter`, `current_population`, `volunteer_banner`, `question`, `conclusion`, `population_note`, `figure_header`, `table_view`, `bars`, `grouped_bars`, `heatmap`, `dumbbell` | Streamlit helpers shared by the views: filters kept in session state, banner, captions and warnings, Vega-Lite charts. No calculation. |
| `views/*.py` | `render` | One module per page. `views/language_adoption.py` is Milad's and is left untouched; `app.py` adds the banner and population caption around it. |
| `app.py` | `cached_survey`, page functions, `PAGES` | Downloads the files if needed, loads the cached survey, draws the shared filter (except on Home), and routes the home page and the five axis pages with `st.navigation`. |
| `tests/` | `conftest.py` and one file per module | pytest tests for every function of `logic.py` and `analysis/`, on small hand-built surveys with values worked out by hand. Run `uv run pytest`. |
| `notebooks/language_adoption.ipynb` | | Milad's exploration notebook. |

## Data flow

```
get_data.fetch ──► data/survey_results_public.csv (not committed)
                         │
          app.cached_survey ─ logic.load_survey          ◄── st.cache_data
                         │ survey: one row per respondent
                         │
     sidebar: ui.population_filter ──► session state (pop_region, pop_experience)
                         │
          logic.population(survey, region, experience[, professionals_only])
                         │ group
                         ▼
     analysis/<axis>.py  (counts, shares, lifts, matrices, conclusion sentence)
                         │ pandas tables
                         ▼
     views/<page>.py ─ ui.py  (banner, question, captions with n, warnings, charts, tables, conclusion)
```

## Definitions and denominators

- For a multiple-choice question, the base counts respondents who selected at least one option, including “Other, please specify”. Only named options are shown. Shares can add up to more than 100%.
- **Used → wanted** (Home, Industrialisation): both shares use the respondents who answered both the past-year and the next-year question, so the gap compares the same people.
- **Retention / admiration** (Databases, testing tools): users who also want the tool next year, divided by users who answered the next-year question. The survey's `<prefix>Admired` columns are this intersection, so they are not loaded separately.
- **Tool categories** (Industrialisation): `TOOL_CATEGORIES` assigns each CloudPlat option to exactly one category (a test checks they are disjoint). Wanted shares are usually lower than used shares, because respondents tick fewer tools for next year, so the page compares gaps between tools rather than reading the sign of one gap. A gap that rounds to zero is written "keeps about the same share". The role heatmap ignores the role filter, since it compares roles.
- **Lift** (Databases): share of starting-database users who use another database, divided by the same share among respondents who did not use the starting database.
- **AI tasks**: base = respondents who answered at least one row of the workflow grid (AIWorkCurrentlyUse, AIWorkExpectMore, AIWorkExpectLess, AIWorkDoNotPlanToUse, AIWorkNotInWorkflow). The chart shows “currently use” and “do not use and do not plan to”.
- **Trust**: “Not sure / I do not use AI tools” is left out. Bands use YearsCode (total years of coding, including education), a different question from the shared WorkExp filter.
- **Learning**: “Prefer not to say” (age) and “Other” (diploma) are left out of comparisons. A new AI skill is any “Yes, …” answer to LearnAI.

## Cache and session state

**Cached** (`st.cache_data`): `cached_survey`, the loaded survey. Its key includes the file path, the file's modification time and the list of loaded columns (`logic.COLUMNS`), so a new download or a new column invalidates it. Streamlit hashes `cached_survey`'s own code, not `load_survey`'s: without the column list in the key, a server kept running while columns were added would serve the old table and raise `KeyError`. Every indicator is recomputed from the cached survey on each run; each page takes well under a second.

**Session state**: Streamlit deletes a widget's key when the widget is not drawn, for example after a page change. `ui.remembered` therefore keeps each filter under a plain key that no widget owns, copies it into the widget (key `_widget_<key>`) on each run, and writes it back through `on_change`. A stored value that is no longer offered (for example a role absent from a new country) falls back to the default.

| Key | Page | Filter |
|---|---|---|
| `pop_region`, `pop_experience` | All (shared) | Country of residence, professional experience |
| `adoption_language` | Language adoption | Language (Milad's widget key) |
| `db_min_users`, `db_start` | Database choices | Minimum users per database, starting database |
| `ind_role`, `ind_category`, `ind_min` | Industrialisation | Role, tool category, minimum respondents |
| `ai_years`, `ai_tool` | AI in development | Total coding experience, AI tool |
| `learn_age`, `learn_degree` | How people learn to code | Age, diploma |

## Branches

The shared dashboard lives on `main`. Each team member develops an axis on a dedicated branch, adds its calculations to `analysis/<axis>.py` with tests, and its page to `views/`. When adding a measure, define its denominator in the analysis code, test it, and state its population in the figure caption.
