# Technology Observatory · Stack Overflow 2026

Which languages and tools should a French engineering school emphasize in next year’s curriculum? This Streamlit dashboard explores what professionals used in the past year and what they want to use next year.

## Run from a fresh clone

Install Git and [uv](https://docs.astral.sh/uv/). The first run requires an internet connection.

```sh
git clone https://github.com/miladdankha/DataScientist.git
cd DataScientist
uv sync --locked
uv run python get_data.py
uv run streamlit run app.py
uv run pytest   # tests for logic.py and analysis/
```

On Streamlit Community Cloud, select `main`, `app.py`, and Python 3.12. The app downloads and verifies the official files on first launch.

For local use, open the URL printed by Streamlit. The project uses Python 3.12. The download script saves the public responses and survey schema in `data/` and verifies each file’s SHA-256 checksum. Both CSVs stay local and can be reused on subsequent runs.

## Read the dashboard

The home page gives the recommendation for the school, **keep the SQL and Python core and open a Rust option**, with the figures behind it: professional developers living in France, compared with the rest of the world. One card per axis links to its page:

- **Language adoption**: who wants a language without having used it yet.
- **Database choices**: usage and retention, a second database for a lab, databases used together.
- **Industrialisation**: cloud, containers, package managers, build and testing tools, by role.
- **AI in development**: tasks handed to AI or kept, trust by experience, LLM vendors.
- **How people learn to code**: learning channels by age, coding and AI side by side, new skills by diploma (all respondents).

The sidebar holds one population filter (country of residence and professional experience) shared by every page, plus each page's own filters. Filters are kept when you change page. Each chart states its population and number of respondents, and warns below 30. Expand the tables to see every value.

Participation was voluntary. The geographic filter describes where respondents live. It provides no direct measure of employer location or hiring demand. Comparisons with respondents outside France are descriptive and do not adjust for differences in group composition.

[Architecture, definitions and guidance for analysis pages](ARCHITECTURE.md) · [Survey files, questionnaire, and license](https://github.com/StackExchange/Survey/tree/main/packages/archive/2026)
