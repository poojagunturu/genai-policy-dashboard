"""Q2: Do paid AI subscriptions go with better outcomes, enough for colleges to consider providing them?"""

from __future__ import annotations

import numpy as np
import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots

from .. import stats, theme
from ..data import ORDERS
from ..theme import rgba

GROUPS = ["Paid", "Free"]


def paid_share_by(df: pd.DataFrame, by: str = "major") -> go.Figure:
    """100% stacked bar: share of paid vs. free students per major (or year)."""
    if df.empty:
        return theme.empty_figure()
    t = stats.share_table(df, by, "paid_label")
    overall = df["paid"].mean()
    fig = go.Figure()
    for group in GROUPS:
        s = t[t["paid_label"] == group]
        fig.add_trace(go.Bar(
            y=s[by].astype(str), x=s["share"], orientation="h", name=group,
            marker_color=theme.PAID_COLORS[group], text=s["share"].map(lambda v: f"{v:.0%}"),
            textposition="inside", insidetextanchor="middle",
            textfont=dict(color="white" if group == "Paid" else theme.INK),
            customdata=s["n"], hovertemplate=f"%{{y}}: %{{x:.1%}} {group.lower()} (n = %{{customdata:,}})<extra></extra>",
        ))
    fig.add_vline(x=overall, line=dict(color=theme.INK, dash="dot", width=1.5))
    shares = t[t["paid_label"] == "Paid"].set_index(by)["share"]
    label = "major" if by == "major" else "year of study"
    theme.titled(fig, f"Share of paid vs. free students by {label}",
                 f"About {overall:.0%} of students pay for an AI subscription, and it varies little by {label} "
                 f"({shares.min():.0%}–{shares.max():.0%}). Dotted line = all students.")
    fig.update_layout(barmode="stack", bargap=0.35)
    fig.update_xaxes(range=[0, 1], tickformat=".0%", title=None)
    fig.update_yaxes(title=None, categoryorder="array", categoryarray=ORDERS[by][::-1], showgrid=False)
    return fig


def hours_density(df: pd.DataFrame) -> go.Figure:
    """Overlaid density curves of weekly AI hours for paid and free students."""
    if df.empty:
        return theme.empty_figure()
    grid = np.linspace(0, 40, 321)
    fig = go.Figure()
    medians = {}
    for group in GROUPS:
        vals = df.loc[df["paid_label"] == group, "ai_hours"].to_numpy()
        if vals.size < 2:
            continue
        dens = stats.density_curve(vals, grid, bounds=(0, 40))
        c = theme.PAID_COLORS[group]
        medians[group] = float(np.median(vals))
        fig.add_trace(go.Scatter(x=grid, y=dens, mode="lines", name=f"{group} (median {medians[group]:.1f} h)",
                                 line=dict(color=c, width=2.5), fill="tozeroy", fillcolor=rgba(c, 0.15),
                                 hovertemplate=f"{group}: %{{x:.1f}} h/week<extra></extra>"))
        fig.add_vline(x=medians[group], line=dict(color=c, dash="dash", width=1.5))
    if len(medians) == 2:
        diff = medians["Paid"] - medians["Free"]
        finding = (f"Paid users spend more time with AI (median {medians['Paid']:.1f} vs. "
                   f"{medians['Free']:.1f} h/week)." if diff > 0.5 else
                   f"Paid and free users spend similar time with AI (medians {medians['Paid']:.1f} vs. "
                   f"{medians['Free']:.1f} h/week).")
    else:
        finding = ""
    theme.titled(fig, "Distribution of weekly GenAI hours, paid vs. free students",
                 f"{finding} Dashed lines = medians.".strip())
    fig.update_xaxes(title="Weekly GenAI hours", range=[0, 40])
    fig.update_yaxes(title="Share of students", showticklabels=False, rangemode="tozero")
    return fig


def use_case_gap(df: pd.DataFrame) -> go.Figure:
    """Diverging bar: share of paid students in each use case minus share of free students."""
    if df.empty or df["paid_label"].nunique() < 2:
        return theme.empty_figure("Need both paid and free students to compare.")
    t = stats.share_table(df, "paid_label", "use_case").pivot(index="use_case", columns="paid_label", values="share")
    t["gap"] = (t["Paid"] - t["Free"]) * 100
    t = t.sort_values("gap")
    colors = [theme.PAID if g >= 0 else theme.FREE for g in t["gap"]]
    fig = go.Figure(go.Bar(
        y=t.index.astype(str), x=t["gap"], orientation="h", marker_color=colors,
        text=t["gap"].map(lambda v: f"{v:+.1f} pts"), textposition="outside",
        customdata=np.stack([t["Paid"] * 100, t["Free"] * 100], axis=-1),
        hovertemplate="%{y}<br>Paid %{customdata[0]:.1f}% vs. free %{customdata[1]:.1f}%<extra></extra>",
    ))
    fig.add_vline(x=0, line=dict(color=theme.INK, width=1))
    lim = max(2.0, float(t["gap"].abs().max()) * 1.4)
    top = t["gap"].idxmax()
    theme.titled(fig, "Share of paid minus share of free students, per primary use case",
                 f"Paid users lean most toward {str(top).lower()} (+{t['gap'].max():.1f} percentage points)."
                 if t["gap"].max() >= 1 else
                 "Paid and free users use AI for the same things (all gaps under 1 percentage point).")
    fig.update_xaxes(range=[-lim, lim], title="← more common among free · more common among paid →",
                     zeroline=False)
    fig.update_yaxes(title=None, showgrid=False)
    return fig


def burnout_stacked(df: pd.DataFrame) -> go.Figure:
    """100% stacked bar of Low / Medium / High burnout for paid and free students."""
    if df.empty:
        return theme.empty_figure()
    t = stats.share_table(df, "paid_label", "burnout")
    fig = go.Figure()
    for level in ORDERS["burnout"]:
        s = t[t["burnout"] == level]
        fig.add_trace(go.Bar(
            y=s["paid_label"].astype(str), x=s["share"], orientation="h", name=level,
            marker_color=theme.BURNOUT_COLORS[level], text=s["share"].map(lambda v: f"{v:.0%}"),
            textposition="inside", insidetextanchor="middle",
            textfont=dict(color="white" if level == "High" else theme.INK),
            hovertemplate=f"%{{y}}: %{{x:.1%}} {level.lower()} burnout risk<extra></extra>",
        ))
    high = t[t["burnout"] == "High"].set_index("paid_label")["share"]
    theme.titled(fig, "Burnout risk level, share of paid and free students",
                 f"High burnout risk: {high.get('Paid', np.nan):.0%} of paid vs. "
                 f"{high.get('Free', np.nan):.0%} of free users.")
    fig.update_layout(barmode="stack", bargap=0.45, legend=dict(traceorder="normal"))
    fig.update_xaxes(range=[0, 1], tickformat=".0%")
    fig.update_yaxes(title=None, categoryorder="array", categoryarray=GROUPS[::-1], showgrid=False)
    return fig


def anxiety_distribution(df: pd.DataFrame) -> go.Figure:
    """Share of each group at each exam-anxiety score (1-10)."""
    if df.empty:
        return theme.empty_figure()
    t = stats.share_table(df, "paid_label", "anxiety")
    fig = go.Figure()
    for group in GROUPS:
        s = t[t["paid_label"] == group]
        fig.add_trace(go.Bar(x=s["anxiety"], y=s["share"], name=group, marker_color=theme.PAID_COLORS[group],
                             hovertemplate=f"{group}: %{{y:.1%}} scored %{{x}}<extra></extra>"))
    means = df.groupby("paid_label", observed=True)["anxiety"].mean()
    theme.titled(fig, "Share of paid and free students at each exam-anxiety score (1–10)",
                 f"Mean self-reported exam anxiety: {means.get('Paid', np.nan):.2f} for paid vs. "
                 f"{means.get('Free', np.nan):.2f} for free users.")
    fig.update_layout(barmode="group", bargap=0.25, bargroupgap=0.05)
    fig.update_xaxes(title="Exam anxiety (1 = minimal, 10 = severe)", dtick=1, range=[0.4, 10.6])
    fig.update_yaxes(title=None, tickformat=".0%", rangemode="tozero")
    return fig


METRICS = [
    # column, label, value format, higher_is_better, full scale of the measure
    ("anxiety", "Mean exam anxiety (1–10)", "{:.2f}", False, [1, 10]),
    ("high_burnout", "% high burnout risk", "{:.1%}", False, [0, 1]),
    ("retention", "Mean skill retention (0–100)", "{:.1f}", True, [0, 100]),
    ("gpa_change", "Mean GPA change (post − pre)", "{:+.3f}", True, [-1, 1]),
]
DIFF_FORMAT = {"anxiety": "{:+.2f}", "high_burnout": "{:+.1%}", "retention": "{:+.1f}", "gpa_change": "{:+.3f}"}


def summary_dumbbell(df: pd.DataFrame) -> go.Figure:
    """One row per outcome; paid and free as the two dots, with 95% intervals. Each row has its own scale."""
    if df.empty or df["paid_label"].nunique() < 2:
        return theme.empty_figure("Need both paid and free students to compare.")
    fig = make_subplots(rows=len(METRICS), cols=1, vertical_spacing=0.15,
                        subplot_titles=[m[1] for m in METRICS])
    better = 0
    for i, (col, label, fmt, higher_better, scale) in enumerate(METRICS, start=1):
        m = stats.mean_table(df, "paid_label", col).set_index("paid_label").reindex(GROUPS)
        fig.add_trace(go.Scatter(x=m["mean"], y=[label, label], mode="lines",
                                 line=dict(color="#CFCFCF", width=6), hoverinfo="skip", showlegend=False),
                      row=i, col=1)
        for group in reversed(GROUPS):  # free first, so the paid dot draws on top
            r = m.loc[group]
            fig.add_trace(go.Scatter(
                x=[r["mean"]], y=[label], mode="markers+text", name=group, showlegend=(i == 1),
                legendrank=GROUPS.index(group),
                marker=dict(color=theme.PAID_COLORS[group], size=14, line=dict(color="white", width=1.5)),
                error_x=dict(type="data", symmetric=False, array=[r["high"] - r["mean"]],
                             arrayminus=[r["mean"] - r["low"]], color=theme.PAID_COLORS[group],
                             thickness=1.2, width=3),
                text=[fmt.format(r["mean"])], textposition="top center" if group == "Paid" else "bottom center",
                textfont=dict(size=11, color=theme.PAID_COLORS[group]),
                hovertemplate=f"{group}: {fmt.format(r['mean'])} (95% CI {fmt.format(r['low'])} to "
                              f"{fmt.format(r['high'])}, n = {int(r['n']):,})<extra></extra>",
            ), row=i, col=1)
        # Full natural scale, so a tiny gap looks tiny (zooming in would exaggerate it).
        fig.update_xaxes(range=scale, row=i, col=1, tickformat=".0%" if col == "high_burnout" else None,
                         nticks=6)
        fig.update_yaxes(showticklabels=False, showgrid=False, row=i, col=1)
        diff = m.loc["Paid", "mean"] - m.loc["Free", "mean"]
        overlap = m.loc["Paid", "low"] <= m.loc["Free", "high"] and m.loc["Free", "low"] <= m.loc["Paid", "high"]
        verdict = "intervals overlap: no clear difference" if overlap else "clear difference"
        fig.add_annotation(text=f"Paid − free: <b>{DIFF_FORMAT[col].format(diff)}</b> ({verdict})",
                           xref=f"x{'' if i == 1 else i} domain", yref=f"y{'' if i == 1 else i} domain",
                           x=1, y=1.02, xanchor="right", yanchor="bottom", showarrow=False,
                           font=dict(size=11, color=theme.MUTED))
        if not overlap and (diff > 0) == higher_better:
            better += 1
    finding = ("Paying does not go with better outcomes on any of these measures."
               if better == 0 else f"Paid users do better on {better} of {len(METRICS)} measures.")
    fig.update_annotations(selector=dict(xref="paper"), font=dict(size=12, color=theme.INK),
                           xanchor="left", x=0, yshift=4)
    fig.update_xaxes(tickfont=dict(size=10, color=theme.MUTED))
    fig.update_layout(legend=dict(x=0.5, xanchor="center", y=1.06, yanchor="bottom"))
    theme.titled(fig, "Exam anxiety, high burnout risk, skill retention and GPA change: paid vs. free means",
                 f"{finding} Dots show each group's mean with a 95% interval, on each measure's full scale; "
                 "dots that sit on top of each other mean no practical difference.")
    return fig
