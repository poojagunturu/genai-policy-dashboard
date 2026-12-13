"""Dash callbacks: global filters, section controls and linked (click-to-focus) views."""

from __future__ import annotations

import json
import pandas as pd
from dash import Dash, Input, Output, State, ctx, html, no_update

from .data import ORDERS, apply_filters
from .figures import overview, q1, q2, q3
from .theme import chart_text
from .layout import TABS

SECTION_IDS = json.dumps([section_id for _, section_id in TABS])
FILTERS = [
    Input("f-major", "value"),
    Input("f-year", "value"),
    Input("f-policy", "value"),
]
MEASURE_FIELDS = {
    "Weekly AI hours": "ai_hours",
    "Skill retention": "retention",
    "GPA change": "gpa_change",
}


def chart_outputs(*ids: str) -> list[Output]:
    """For each chart id: its figure, its HTML title and its HTML subtitle."""
    return [
        o
        for i in ids
        for o in (
            Output(i, "figure"),
            Output(f"{i}-title", "children"),
            Output(f"{i}-sub", "children"),
        )
    ]


def unpack(*figs) -> tuple:
    """Turn figures into (figure, title, subtitle) triples matching ``chart_outputs``."""
    return tuple(x for f in figs for x in (f, *chart_text(f)))


def register(app: Dash, df: pd.DataFrame) -> None:
    total = len(df)

    def filtered(majors, years, policies) -> pd.DataFrame:
        return apply_filters(df, majors, years, policies)

    # ---- Tabs: show the selected section, hide the rest. Runs in the browser, so switching is instant.
    # All sections stay in the page, so filters, focus clicks and toggles keep their state across tabs.
    app.clientside_callback(
        f"""
        function(selected) {{
            return {SECTION_IDS}.map(id => id === selected ? {{}} : {{display: "none"}});
        }}
        """,
        [Output(section_id, "style") for _, section_id in TABS],
        Input("tabs", "value"),
    )

    @app.callback(
        Output("f-major", "value"),
        Output("f-year", "value"),
        Output("f-policy", "value"),
        Output("q1-skill", "value"),
        Output("q2-usage", "value"),
        Input("reset", "n_clicks"),
        prevent_initial_call=True,
    )
    def reset(_):
        return None, None, None, "All", "All"

    @app.callback(
        Output("filter-count", "children"),
        Output("kpis", "children"),
        *chart_outputs("ov-hist"),
        *FILTERS,
    )
    def update_overview(majors, years, policies):
        d = filtered(majors, years, policies)
        tiles = [
            html.Div(
                [
                    html.Div(v, className="kpi-value"),
                    html.Div(lbl, className="kpi-label"),
                ],
                className="kpi",
            )
            for v, lbl in overview.kpis(d)
        ]
        count = (
            f"Showing {len(d):,} of {total:,} students"
            if len(d) < total
            else f"Showing all {total:,} students"
        )
        return count, tiles, *unpack(overview.hours_histogram(d))

    # ---- Q1: click a use case to focus; click it again (or Clear) to unfocus.
    @app.callback(
        Output("q1-focus", "data"),
        Input("q1-box", "clickData"),
        Input("q1-heatmap", "clickData"),
        Input("q1-clear", "n_clicks"),
        Input("reset", "n_clicks"),
        State("q1-focus", "data"),
        prevent_initial_call=True,
    )
    def set_q1_focus(box_click, heat_click, _clear, _reset, current):
        trigger = ctx.triggered_id
        if trigger in ("q1-clear", "reset"):
            return None
        click = box_click if trigger == "q1-box" else heat_click
        if not click:
            return no_update
        chosen = click["points"][0]["y"]
        return None if chosen == current else chosen

    @app.callback(
        *chart_outputs("q1-density", "q1-box", "q1-heatmap", "q1-skill-multiples"),
        Output("q1-focus-label", "children"),
        Output("q1-lead", "children"),
        *FILTERS,
        Input("q1-skill", "value"),
        Input("q1-focus", "data"),
    )
    def update_q1(majors, years, policies, skill, focus):
        d = filtered(majors, years, policies)
        d_skill = d if skill in (None, "All") else d[d["prompt_skill"] == skill]
        lead = q1_lead(d)
        return (
            *unpack(
                q1.hours_vs_retention(d_skill, focus),
                q1.use_case_box(d_skill, focus),
                q1.interaction_heatmap(d_skill, focus),
                q1.skill_small_multiples(d),
            ),
            focus or "none",
            lead,
        )

    # ---- Q2
    @app.callback(
        *chart_outputs(
            "q2-summary",
            "q2-share",
            "q2-hours",
            "q2-usecase",
            "q2-burnout",
            "q2-anxiety",
        ),
        Output("q2-lead", "children"),
        *FILTERS,
        Input("q2-usage", "value"),
        Input("q2-by", "value"),
    )
    def update_q2(majors, years, policies, usage, by):
        d = filtered(majors, years, policies)
        if usage not in (None, "All"):
            d = d[d["usage_level"] == usage]
        by_field = "year" if by == "Year" else "major"
        return (
            *unpack(
                q2.summary_dumbbell(d),
                q2.paid_share_by(d, by_field),
                q2.hours_density(d),
                q2.use_case_gap(d),
                q2.burnout_stacked(d),
                q2.anxiety_distribution(d),
            ),
            q2_lead(d),
        )

    # ---- Q3: click a policy bar to highlight it in the box plot.
    @app.callback(
        Output("q3-focus", "data"),
        Input("q3-direct", "clickData"),
        Input("reset", "n_clicks"),
        State("q3-focus", "data"),
        prevent_initial_call=True,
    )
    def set_q3_focus(click, _reset, current):
        if ctx.triggered_id == "reset" or not click:
            return None
        chosen = click["points"][0]["x"]
        return None if chosen == current else chosen

    @app.callback(
        *chart_outputs("q3-direct", "q3-mix", "q3-box"),
        Output("q3-lead", "children"),
        *FILTERS,
        Input("q3-measure", "value"),
        Input("q3-focus", "data"),
    )
    def update_q3(majors, years, policies, measure, focus):
        d = filtered(majors, years, policies)
        field = MEASURE_FIELDS.get(measure, "ai_hours")
        return (
            *unpack(
                q3.direct_answer_by_policy(d, focus),
                q3.use_case_mix_by_policy(d),
                q3.policy_box(d, field, focus),
            ),
            q3_lead(d),
        )


# ---- Section leads: one data-driven sentence that answers the question for the current filters.


def q1_lead(d: pd.DataFrame) -> str:
    if d.empty:
        return ""
    heavy = d[d["ai_hours"] >= 20]
    light = d[d["ai_hours"] < 10]
    by_heavy = heavy.groupby("use_case", observed=True)["retention"].mean()
    by_light = light.groupby("use_case", observed=True)["retention"].mean()
    drop = (by_light - by_heavy).dropna().sort_values(ascending=False)
    skill = d.groupby("prompt_skill", observed=True)["retention"].mean()
    if drop.empty:
        return ""
    worst = drop.index[0]
    parts = [
        f"Going from light (<10 h) to heavy (20+ h) use, retention drops most for {str(worst).lower()} "
        f"({by_light[worst]:.0f} → {by_heavy[worst]:.0f})"
    ]
    if len(drop) > 1:
        parts.append(
            f"; for the other use cases the drop is at most {drop.iloc[1]:.0f} points"
        )
    parts.append(". ")
    if {"Advanced", "Beginner"} <= set(skill.index):
        parts.append(
            f"Advanced prompters average {skill['Advanced']:.0f} vs. {skill['Beginner']:.0f} for beginners."
        )
    return "".join(parts)


def q2_lead(d: pd.DataFrame) -> str:
    if d.empty or d["paid_label"].nunique() < 2:
        return ""
    m = d.groupby("paid_label", observed=True)[
        ["retention", "anxiety", "high_burnout"]
    ].mean()
    return (
        f"Paid vs. free: retention {m.loc['Paid', 'retention']:.1f} vs. {m.loc['Free', 'retention']:.1f}, "
        f"exam anxiety {m.loc['Paid', 'anxiety']:.2f} vs. {m.loc['Free', 'anxiety']:.2f}, "
        f"high burnout {m.loc['Paid', 'high_burnout']:.0%} vs. {m.loc['Free', 'high_burnout']:.0%}."
    )


def q3_lead(d: pd.DataFrame) -> str:
    if d.empty:
        return ""
    share = (
        d.groupby("policy", observed=True)["direct_answer"]
        .mean()
        .reindex(ORDERS["policy"])
        .dropna()
    )
    hours = (
        d.groupby("policy", observed=True)["ai_hours"]
        .mean()
        .reindex(ORDERS["policy"])
        .dropna()
    )
    if share.empty:
        return ""
    return (
        f"Direct-answer use ranges {share.min():.1%}–{share.max():.1%} across policies, and weekly hours "
        f"{hours.min():.1f}–{hours.max():.1f}."
    )
