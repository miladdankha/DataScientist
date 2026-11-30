"""Streamlit helpers shared by every page: banner, population captions, remembered filters, charts.

Display only: no calculation happens here.
"""
import streamlit as st

from logic import ALL_LEVELS, EXPERIENCE, MIN_RESPONDENTS, country_options

VOLUNTEERS = (
    "Respondents are volunteers who answered an online survey. "
    "Every share describes these respondents only, not all developers."
)
PROFESSIONALS = "professional developers (code is a primary part of their job)"
EVERYONE = "all respondents (professionals, students, hobbyists and others)"
# Validated categorical slots 1 and 2 (dataviz reference palette), and a neutral grey.
BLUE, ORANGE, GREY = "#257de0", "#f47230", "#9c9c9c"
WIDGET = "_widget_"
# Shared population filter: non-widget keys that survive page changes.
REGION_KEY, EXPERIENCE_KEY = "pop_region", "pop_experience"


# Filters ----------------------------------------------------------------------------------

def _store(key):
    st.session_state[key] = st.session_state[WIDGET + key]


def remembered(widget, label, key, default, options=None, **kwargs):
    """Draw a widget whose value lives under a plain session-state key.

    Streamlit deletes a widget's own key when the widget is not drawn (for example on another
    page). The value is kept under `key`, which no widget owns, and copied into the widget on
    each run; the widget writes it back through on_change.
    """
    if options is not None:
        options = list(options)
        if st.session_state.get(key) not in options:
            st.session_state[key] = default if default in options else options[0]
        kwargs["options"] = options
    elif key not in st.session_state:
        st.session_state[key] = default
    st.session_state[WIDGET + key] = st.session_state[key]
    widget(label, key=WIDGET + key, on_change=_store, args=(key,), **kwargs)
    return st.session_state[key]


def population_filter(survey):
    """The single shared population filter, drawn in the sidebar. Returns (region, experience)."""
    with st.sidebar:
        st.header("Population")
        region = remembered(st.selectbox, "Country of residence", REGION_KEY, "France", country_options(survey))
        experience = remembered(st.selectbox, "Professional experience", EXPERIENCE_KEY, ALL_LEVELS, EXPERIENCE)
    return region, experience


def current_population():
    """The shared filter's values, also when the filter is not drawn on this page."""
    return st.session_state.get(REGION_KEY, "France"), st.session_state.get(EXPERIENCE_KEY, ALL_LEVELS)


# Text -------------------------------------------------------------------------------------

def volunteer_banner():
    st.info(VOLUNTEERS, icon=":material/info:")


def question(text):
    """Every page opens with its question for the school."""
    st.markdown(f"#### Question for the school\n{text}")
    volunteer_banner()


def conclusion(sentence):
    """Every page ends with a one-sentence conclusion computed from the data."""
    st.divider()
    st.markdown(f"**Conclusion.** {sentence}")


def population_note(region, n, answered, experience=ALL_LEVELS, who=PROFESSIONALS):
    """Who, which year and how many respondents a figure describes."""
    band = "" if experience == ALL_LEVELS else f" · {experience.lower()} of professional experience"
    return (
        f"2026 Stack Overflow Developer Survey · {region} · {who}{band} · "
        f"n = {n:,} respondents {answered} · volunteers, not all developers"
    )


def figure_header(title, note, n):
    """Title, population caption and, below MIN_RESPONDENTS, a warning."""
    st.subheader(title)
    st.caption(note)
    if n < MIN_RESPONDENTS:
        st.warning(
            f"Only {n:,} respondents behind this figure. Below {MIN_RESPONDENTS}, "
            "percentages can change a lot with a few answers.",
            icon=":material/warning:",
        )


def table_view(table, percent_columns=(), label="View the table", **formats):
    with st.expander(label):
        config = {column: st.column_config.NumberColumn(format="%.1f%%") for column in percent_columns}
        config.update({column: st.column_config.NumberColumn(format=fmt) for column, fmt in formats.items()})
        st.dataframe(table, hide_index=True, column_config=config)


# Charts (Vega-Lite specs) -----------------------------------------------------------------

def tooltip(*fields):
    """Tooltip entries: plain names, or (name, format) for numbers."""
    return [
        {"field": f[0], "type": "quantitative", "format": f[1]} if isinstance(f, tuple) else {"field": f}
        for f in fields
    ]


def bars(data, x, y, x_title, order=None, tip=(), color=BLUE, domain=(0, 100)):
    st.vega_lite_chart(data, {
        "mark": {"type": "bar", "color": color, "cornerRadiusEnd": 4},
        "encoding": {
            "x": {"field": x, "type": "quantitative", "title": x_title,
                  **({"scale": {"domain": list(domain)}} if domain else {})},
            "y": {"field": y, "type": "nominal", "sort": order or "-x", "title": None},
            "tooltip": tooltip(*tip) or tooltip(y, (x, ".1f")),
        },
    }, width="stretch")


def grouped_bars(data, y, value, series, series_order, x_title, order=None, tip=(), colors=(BLUE, ORANGE)):
    """Horizontal bars, one per series inside each category. Data in long format."""
    st.vega_lite_chart(data, {
        "mark": {"type": "bar", "cornerRadiusEnd": 4},
        "encoding": {
            "x": {"field": value, "type": "quantitative", "scale": {"domain": [0, 100]}, "title": x_title},
            "y": {"field": y, "type": "nominal", "sort": order or "-x", "title": None},
            "yOffset": {"field": series, "sort": list(series_order)},
            "color": {"field": series, "type": "nominal",
                      "scale": {"domain": list(series_order), "range": list(colors)},
                      "legend": {"orient": "top", "title": None}},
            "tooltip": tooltip(*tip) or tooltip(y, series, (value, ".1f")),
        },
    }, width="stretch")


def heatmap(data, x, y, value, x_order, y_order, legend, tip=(), text_threshold=55):
    """Sequential one-hue heatmap with the rounded value in each cell."""
    st.vega_lite_chart(data, {
        "height": max(34 * len(y_order), 120),
        "encoding": {
            "x": {"field": x, "type": "nominal", "sort": list(x_order), "title": None, "axis": {"labelAngle": -40}},
            "y": {"field": y, "type": "nominal", "sort": list(y_order), "title": None, "axis": {"labelLimit": 260}},
        },
        "layer": [
            {
                "mark": {"type": "rect", "stroke": "white", "strokeWidth": 2},
                "encoding": {
                    "color": {"field": value, "type": "quantitative",
                              "scale": {"scheme": "blues", "domain": [0, 100]}, "title": legend},
                    "tooltip": tooltip(*tip) or tooltip(y, x, (value, ".1f")),
                },
            },
            {
                "mark": {"type": "text", "fontSize": 11},
                "encoding": {
                    "text": {"field": value, "type": "quantitative", "format": ".0f"},
                    "color": {"condition": {"test": f"datum['{value}'] > {text_threshold}", "value": "white"},
                              "value": "#191919"},
                },
            },
        ],
    }, width="stretch", height=max(34 * len(y_order), 120) + 140)


def dumbbell(data, y, start, end, labels, x_title, order=None, tip=()):
    """One row per category: a grey line from `start` to `end`, a dot at each end."""
    long_tip = tooltip(*tip) or tooltip(y, (start, ".1f"), (end, ".1f"))
    st.vega_lite_chart(data, {
        "encoding": {"y": {"field": y, "type": "nominal", "sort": order, "title": None}},
        "layer": [
            {
                "mark": {"type": "rule", "color": GREY, "strokeWidth": 2},
                "encoding": {
                    "x": {"field": start, "type": "quantitative", "scale": {"domain": [0, 100]}, "title": x_title},
                    "x2": {"field": end},
                },
            },
            {
                "transform": [{"fold": [start, end], "as": ["Measure", "Share"]},
                              {"calculate": f"datum.Measure === '{start}' ? '{labels[0]}' : '{labels[1]}'", "as": "Measure"}],
                "mark": {"type": "point", "filled": True, "size": 110, "opacity": 1,
                         "stroke": "white", "strokeWidth": 2},
                "encoding": {
                    "x": {"field": "Share", "type": "quantitative"},
                    "color": {"field": "Measure", "type": "nominal",
                              "scale": {"domain": list(labels), "range": [BLUE, ORANGE]},
                              "legend": {"orient": "top", "title": None}},
                    "tooltip": long_tip,
                },
            },
        ],
    }, width="stretch")
