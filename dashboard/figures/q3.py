"""Q3: Is a strict AI-use policy enough to regulate AI usage?"""

from __future__ import annotations

import numpy as np
import pandas as pd
import plotly.graph_objects as go

from .. import stats, theme
from ..data import ORDERS
from ..theme import rgba


def direct_answer_by_policy(df: pd.DataFrame, focus: str | None = None) -> go.Figure:
    """Bar of % of students whose main use is direct answers, by policy, with 95% Wilson intervals."""
    if df.empty:
        return theme.empty_figure()
    t = stats.proportion_table(df, "policy", "direct_answer")
    overall = df["direct_answer"].mean()
    colors = [theme.DIRECT if focus in (None, p) else rgba(theme.DIRECT, 0.3) for p in t["policy"]]
    fig = go.Figure(go.Bar(
        x=t["policy"].astype(str), y=t["share"], marker_color=colors, width=0.55,
        error_y=dict(type="data", symmetric=False, array=t["high"] - t["share"],
                     arrayminus=t["share"] - t["low"], color=theme.INK, thickness=1.5, width=8),
        text=t["share"].map(lambda v: f"{v:.1%}"), textposition="inside", insidetextanchor="start",
        textfont=dict(color="white", size=13),
        customdata=np.stack([t["low"], t["high"], t["successes"], t["n"]], axis=-1),
        hovertemplate=("%{x}<br>%{y:.1%} mainly use AI for direct answers"
                       "<br>95% CI %{customdata[0]:.1%}–%{customdata[1]:.1%}"
                       "<br>%{customdata[2]:,} of %{customdata[3]:,} students<extra></extra>"),
    ))
    fig.add_hline(y=overall, line=dict(color=theme.INK, dash="dot", width=1.5))
    fig.add_annotation(x=1, xref="paper", xanchor="right", y=top_value(t, overall), yanchor="top",
                       text=f"dotted line = all students ({overall:.1%})", showarrow=False,
                       font=dict(size=11, color=theme.MUTED))
    by_policy = t.set_index("policy")
    ban = by_policy["share"].get("Strict ban", np.nan)
    others = by_policy.drop(index="Strict ban", errors="ignore")
    ci_overlap = pd.notna(ban) and not others.empty and bool(
        ((others["low"] <= by_policy.loc["Strict ban", "high"])
         & (by_policy.loc["Strict ban", "low"] <= others["high"])).all())
    if ci_overlap:
        finding = (f"Under a strict ban, {ban:.0%} still rely mainly on direct answers, "
                   "about the same as under the other policies.")
    elif pd.notna(ban):
        finding = f"Under a strict ban, {ban:.0%} rely mainly on direct answers."
    else:
        finding = ""
    theme.titled(fig, "Share of students whose primary AI use is direct answers, by institutional policy",
                 f"{finding} Whiskers = 95% interval; dotted line = all students.".strip())
    fig.update_yaxes(range=[0, top_value(t, overall)], tickformat=".0%", title=None)
    fig.update_xaxes(title=None, categoryorder="array", categoryarray=ORDERS["policy"],
                     tickvals=ORDERS["policy"], ticktext=[SHORT[p] for p in ORDERS["policy"]])
    fig.update_layout(bargap=0.4)
    return fig


def use_case_mix_by_policy(df: pd.DataFrame) -> go.Figure:
    """100% stacked bars of all five use cases per policy, with direct answers first so it lines up."""
    if df.empty:
        return theme.empty_figure()
    t = stats.share_table(df, "policy", "use_case")
    fig = go.Figure()
    for uc in ORDERS["use_case"]:
        s = t[t["use_case"] == uc]
        if s.empty:
            continue
        is_focus = uc == "Direct answers"
        fig.add_trace(go.Bar(
            y=s["policy"].astype(str), x=s["share"], orientation="h", name=uc,
            marker=dict(color=theme.USE_CASE_COLORS[uc], line=dict(color="white", width=1)),
            text=s["share"].map(lambda v: f"{v:.0%}"), textposition="inside", insidetextanchor="middle",
            textfont=dict(color="white" if is_focus or uc == "Summarizing" else theme.INK, size=11),
            hovertemplate=f"%{{y}}: %{{x:.1%}} {uc.lower()}<extra></extra>",
        ))
    spread = t.groupby("use_case", observed=True)["share"].agg(lambda s: s.max() - s.min()).max()
    theme.titled(fig, "Share of students by primary AI use case, per institutional policy",
                 (f"The mix of uses is nearly identical under every policy: no use case moves more than "
                  f"{spread * 100:.1f} percentage points. " if spread < 0.03 else "")
                 + "Direct answers come first so the segments line up.")
    fig.update_layout(barmode="stack", bargap=0.4, legend=dict(traceorder="normal"))
    fig.update_xaxes(range=[0, 1], tickformat=".0%")
    fig.update_yaxes(title=None, categoryorder="array", categoryarray=ORDERS["policy"][::-1], showgrid=False)
    return fig


SHORT = {"Strict ban": "Strict ban", "Allowed with citation": "Allowed with<br>citation",
         "Actively encouraged": "Actively<br>encouraged"}


def top_value(t: pd.DataFrame, overall: float) -> float:
    return max(float(t["high"].max()) * 1.3, overall * 1.35, 0.05)


MEASURES = {
    "ai_hours": ("Weekly GenAI hours", [0, 40]),
    "retention": ("Skill retention (0–100)", [0, 100]),
    "gpa_change": ("GPA change (post − pre)", None),
}


def policy_box(df: pd.DataFrame, measure: str = "ai_hours", focus: str | None = None) -> go.Figure:
    """Box plot of a measure by policy (weekly hours by default)."""
    if df.empty:
        return theme.empty_figure()
    label, rng = MEASURES[measure]
    q = df.groupby("policy", observed=True)[measure].describe(percentiles=[0.05, 0.25, 0.5, 0.75, 0.95])
    fig = go.Figure()
    for policy, row in q.iterrows():
        c = theme.INK if focus in (None, policy) else theme.OTHER
        fig.add_trace(go.Box(
            x=[policy], q1=[row["25%"]], median=[row["50%"]], q3=[row["75%"]], lowerfence=[row["5%"]],
            upperfence=[row["95%"]], mean=[row["mean"]], boxmean=True, name=str(policy), showlegend=False,
            marker_color=c, line=dict(color=c), fillcolor=rgba(c, 0.12),
            hovertemplate=(f"<b>{policy}</b><br>Median {row['50%']:.2f} · mean {row['mean']:.2f}"
                           f"<br>Middle 50%: {row['25%']:.2f}–{row['75%']:.2f}<br>n = {int(row['count']):,}"
                           "<extra></extra>"),
        ))
    med = q["50%"]
    fmt = "{:+.2f}" if measure == "gpa_change" else "{:.1f}"
    low, high = fmt.format(med.min()), fmt.format(med.max())
    finding = (f"Medians are {low} under every policy." if low == high
               else f"Medians range from {low} to {high} across policies.")
    theme.titled(fig, f"{label} box plots per institutional policy",
                 f"{finding} Box = middle 50%, whiskers = 5th–95th percentile, dashed = mean.")
    fig.update_yaxes(title=label, range=rng)
    fig.update_xaxes(title=None, categoryorder="array", categoryarray=ORDERS["policy"])
    return fig
