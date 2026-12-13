"""Page layout: header, global filters, one section per proposal question, and About & Limitations."""

from __future__ import annotations

from dash import dcc, html

from .data import ORDERS, DataReport

GRAPH_CONFIG = {"displaylogo": False, "modeBarButtonsToRemove": ["lasso2d", "select2d", "autoScale2d"],
                "toImageButtonOptions": {"format": "png", "scale": 2}}


def graph(id_: str, height: int = 420, cls: str = "") -> html.Div:
    """A chart card: HTML title and subtitle (filled by callbacks) above a Plotly graph."""
    return html.Div([
        html.Div([html.H3(id=f"{id_}-title", className="chart-title"),
                  html.P(id=f"{id_}-sub", className="chart-sub")], className="chart-head"),
        dcc.Loading(dcc.Graph(id=id_, config=GRAPH_CONFIG, style={"height": f"{height}px"}),
                    type="dot", color="#1170AA"),
    ], className=f"card {cls}")


def radio(id_: str, options: list[str], value: str, label: str) -> html.Div:
    return html.Div([
        html.Span(label, className="control-label"),
        dcc.RadioItems(id=id_, options=[{"label": o, "value": o} for o in options], value=value,
                       className="pills", inputClassName="pill-input", labelClassName="pill"),
    ], className="control")


def section(id_: str, kicker: str, question: str, lead: str, hint: str, children: list) -> html.Section:
    return html.Section([
        html.Div([
            html.Div(kicker, className="kicker"),
            html.H2(question),
            html.P(lead, id=f"{id_}-lead", className="lead"),
            html.P(hint, className="hint"),
        ], className="section-head"),
        *children,
    ], id=id_, className="section")

TABS = [("Overview", "#overview"), ("Q1 Retention", "#q1"), ("Q2 Subscriptions", "#q2"), ("Q3 Policy", "#q3"), ("About & limitations", "#about")]

def tab_bar() -> dcc.Tabs:
    return dcc.Tabs(
        id="tabs", value=TABS[0][1], persistence=True, persistence_type="session", className="tabs", parent_className="tabs-parent", children=[
            dcc.Tab(label=label, value=value, className="tab", selected_className="tab--selected") for label, value in TABS
        ],
    )


def header() -> html.Header:
    return html.Header([
        html.Div([
            html.H1("Gen AI Usage Trends to Inform AI Use Policy in Higher Education"),
            html.P("An interactive prototype of the evidence a university would want before writing a GenAI policy.",
                   className="subtitle"),
        ], className="title-block"),
        html.Div([
            html.Strong("Prototype on synthetic data. "),
            "All 50,000 records come from a generated Kaggle dataset. Patterns show how the data was generated, "
            "not how real students behave, so read every finding as a demonstration of what the dashboard "
            "could reveal with real data.",
        ], className="banner"),
    ], className="header")


def filter_bar() -> html.Div:
    def dd(id_, field, label):
        return html.Div([
            html.Label(label, htmlFor=id_, className="control-label"),
            dcc.Dropdown(id=id_, options=ORDERS[field], multi=True, placeholder="All", clearable=True),
        ], className="filter")

    return html.Div([
        html.Span("Filters apply to every chart", className="filter-title"),
        dd("f-major", "major", "Major"),
        dd("f-year", "year", "Year of study"),
        dd("f-policy", "policy", "Institutional policy"),
        html.Button("Reset all", id="reset", n_clicks=0, className="button"),
        html.Span(id="filter-count", className="filter-count"),
    ], className="filter-bar")


def overview() -> html.Section:
    tasks = [
        ("Q1", "Compare skill retention across use cases at each level of weekly use, and by prompt skill."),
        ("Q2", "Compare paid and free students on usage, use cases, anxiety, burnout and retention."),
        ("Q3", "Check whether a strict policy lowers direct-answer use or weekly hours."),
        ("All", "Filter by major, year or policy to see whether a pattern holds within a group."),
    ]
    return section(
        "overview", "Overview", "Who is in the data, and how much do they use AI?",
        "Most students use AI lightly; a thin tail uses it heavily. Keep that in mind when reading results "
        "for heavy users: they rest on far fewer students.",
        "Hover any chart for exact values and sample sizes (n).",
        [
            html.Div(id="kpis", className="kpis"),
            html.Div([
                graph("ov-hist", 340, "span-2"),
                # html.Div([
                #     html.H3("What you can do here"),
                #     html.Ul([html.Li([html.Strong(f"{k}: "), v]) for k, v in tasks]),
                # ], className="card text-card"),
            ], className="grid-1"),
        ],
    )


def q1() -> html.Section:
    return section(
        "q1", "Question 1", "How do weekly AI use, purpose of use and prompt skill relate to skill retention?",
        "", "Click a use case in the box plot to focus the density and heatmap on it. "
            "Use the prompt-skill switch to filter every Q1 chart.",
        [
            html.Div([
                radio("q1-skill", ["All"] + ORDERS["prompt_skill"], "All", "Prompt skill"),
                html.Div([html.Span("Focused use case: ", className="control-label"),
                          html.Span("none", id="q1-focus-label", className="focus-chip"),
                          html.Button("Clear", id="q1-clear", n_clicks=0, className="button small")],
                         className="control"),
            ], className="controls"),
            html.Div([graph("q1-density", 440, "span-2"), graph("q1-box", 440)], className="grid-3"),
            html.Div([graph("q1-heatmap", 400)], className="grid-1"),
            html.Div([graph("q1-skill-multiples", 360)], className="grid-1"),
        ],
    )


def q2() -> html.Section:
    return section(
        "q2", "Question 2",
        "Do paid AI subscriptions go with better outcomes, enough for colleges to consider providing them?",
        "", "Use the usage-level switch to compare light and heavy users. Every Q2 chart updates.",
        [
            html.Div([
                radio("q2-usage", ["All"] + ORDERS["usage_level"], "All", "Weekly AI use"),
                radio("q2-by", ["Major", "Year"], "Major", "Paid share by"),
            ], className="controls"),
            html.Div([graph("q2-summary", 460, "span-2"), graph("q2-share", 460)], className="grid-3"),
            html.Div([graph("q2-hours", 360), graph("q2-usecase", 360), graph("q2-burnout", 360)],
                     className="grid-3"),
            html.Div([graph("q2-anxiety", 320)], className="grid-1"),
        ],
    )


def q3() -> html.Section:
    return section(
        "q3", "Question 3", "Is a strict AI-use policy enough to regulate AI usage?",
        "", "Click a policy bar to highlight it in the box plot. Switch the measure the box plot shows.",
        [
            html.Div([graph("q3-direct", 440), graph("q3-mix", 440, "span-2")], className="grid-3"),
            html.Div([
                radio("q3-measure", ["Weekly AI hours", "Skill retention", "GPA change"], "Weekly AI hours",
                      "Box plot shows"),
            ], className="controls"),
            html.Div([graph("q3-box", 400)], className="grid-1"),
        ],
    )


def about(report: DataReport) -> html.Section:
    quality = "passed" if report.ok else "found issues (see console)"
    cards = [
        ("Data", [
            "Kaggle, “Impact of AI on Students” (CC0): 50,000 synthetic student records, 16 fields.",
            f"Checks on load {quality}: {report.rows:,} rows, {report.missing_values} missing values, "
            f"{report.duplicate_ids} duplicate IDs, all numeric fields inside their documented ranges."
            if report.ok else f"{report.rows:,} rows loaded; see the console for data-quality warnings.",
            "Preprocessing: readable category labels, natural order for ordinal fields, GPA change "
            "(post − pre), 5-hour usage bands, and Low/Medium/High usage levels (<5, 5–15, 15+ h).",
        ]),
        ("What this cannot tell you", [
            "Synthetic data: every pattern reflects the generator's rules, not real students.",
            "No causality: a one-time snapshot cannot show that AI use causes lower retention.",
            "Self-reported fields: prompt skill, anxiety and dependency are self-ratings.",
            "Thin tail: few students use AI 25+ hours a week, so those averages are less stable; "
            "hover for n, and heatmap cells under 30 students are hidden.",
            "Averages hide spread: check the box plots and IQR bands before drawing conclusions.",
        ]),
        ("Using it with real data", [
            "Replace data/ai_student_impact_dataset.csv with institutional survey data that uses the same "
            "16 columns and restart the app. Every chart, filter and interaction carries over.",
            "A real survey should add an objective skill assessment in place of self-rated retention, and a "
            "measure of how policies are enforced, not just what they say.",
        ]),
        ("Design notes", [
            "One colour per meaning: vermillion = direct answers, blue = paid, grey = free or context; "
            "ordinal fields use single-hue ramps. All hues are colour-blind safe and directly labelled.",
            "Bars and stacked bars start at zero; dumbbells and box plots are read by position.",
            "Titles state the finding and update with the filters.",
        ]),
    ]
    return html.Section([
        html.Div([html.Div("About", className="kicker"), html.H2("About & limitations")], className="section-head"),
        html.Div([html.Div([html.H3(t), html.Ul([html.Li(x) for x in items])], className="card text-card")
                  for t, items in cards], className="grid-4"),
    ], id="about", className="section")


def build(report: DataReport) -> html.Div:
    return html.Div([
        dcc.Store(id="q1-focus"),
        dcc.Store(id="q3-focus"),
        header(),
        html.Div([tab_bar(), filter_bar()], className="sticky-top"),
        html.Main([overview(), q1(), q2(), q3(), about(report)]),
        html.Footer("Venkata Pooja Gunturu · Information Visualization (CS-GY 6313) · NYU · Fall 2026 · "
                    "Built with Python, Dash and Plotly", className="footer"),
    ], className="page")
