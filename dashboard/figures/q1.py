"""Q1: How do weekly AI usage, purpose of use and prompt-engineering skill relate to skill retention?"""

from __future__ import annotations

import numpy as np
import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots

from .. import stats, theme
from ..theme import rgba as _rgba
from ..data import HOUR_EDGES, HOUR_LABELS, ORDERS

MIN_CELL = 30  # heatmap cells with fewer students are left blank
BAND_MID = {label: (lo + (hi if np.isfinite(hi) else 40)) / 2
            for label, lo, hi in zip(HOUR_LABELS, HOUR_EDGES[:-1], HOUR_EDGES[1:])}


def _trend(df: pd.DataFrame) -> pd.DataFrame:
    t = stats.binned_trend(df, "hours_band", "retention")
    t = t[t["n"] >= MIN_CELL].copy()
    t["x"] = t["hours_band"].map(BAND_MID).astype(float)
    return t


def hours_vs_retention(df: pd.DataFrame, focus: str | None = None) -> go.Figure:
    """2D density of hours vs retention with a binned-mean line and an IQR band on top."""
    if df.empty:
        return theme.empty_figure()
    sub = df if focus is None else df[df["use_case"] == focus]
    color = theme.DIRECT if focus == "Direct answers" else (theme.PAID if focus else theme.INK)
    label = focus or "All use cases"

    fig = go.Figure()
    fig.add_trace(go.Histogram2d(
        x=sub["ai_hours"], y=sub["retention"],
        xbins=dict(start=0, end=40, size=1), ybins=dict(start=0, end=100, size=2.5),
        colorscale=theme.DENSITY, showscale=False, zsmooth=False,
        hovertemplate="%{x} h/week, retention %{y}: %{z} students<extra></extra>",
    ))
    t = _trend(sub)
    fig.add_trace(go.Scatter(
        x=np.concatenate([t["x"], t["x"][::-1]]), y=np.concatenate([t["q3"], t["q1"][::-1]]),
        mode="lines", fill="toself", fillcolor=_rgba(color, 0.18), line=dict(width=0),
        hoverinfo="skip", name="Middle 50% of students",
    ))
    fig.add_trace(go.Scatter(
        x=t["x"], y=t["mean"], mode="lines+markers", line=dict(color=color, width=3),
        marker=dict(size=7), name=f"Mean retention ({label})",
        customdata=np.stack([t["hours_band"].astype(str), t["n"], t["q1"], t["q3"]], axis=-1),
        hovertemplate=("%{customdata[0]} h/week<br>Mean retention %{y:.1f}"
                       "<br>Middle 50%: %{customdata[2]:.1f}–%{customdata[3]:.1f}"
                       "<br>n = %{customdata[1]:,}<extra></extra>"),
    ))
    first, last = t.iloc[0], t.iloc[-1]
    if abs(last["mean"] - first["mean"]) < 2:
        headline = f"{label}: mean retention stays near {first['mean']:.0f} at every level of use."
    else:
        verb = "falls" if last["mean"] < first["mean"] else "rises"
        headline = (f"{label}: mean retention {verb} from {first['mean']:.0f} to {last['mean']:.0f} "
                    f"as weekly use goes from {first['hours_band']} to {last['hours_band']} h.")
    theme.titled(fig, 
                 "Mean skill retention per 5-hour band of weekly genAI usage hours",
                 headline)
    fig.update_xaxes(title="Weekly GenAI hours", range=[0, 40])
    fig.update_yaxes(title="Skill retention (0–100)", range=[0, 100])
    fig.update_layout(legend=dict(y=1.02, yanchor="bottom", x=0))
    return fig


def use_case_box(df: pd.DataFrame, focus: str | None = None) -> go.Figure:
    """One box per use case, sorted by median retention. Click a box to focus the other views."""
    if df.empty:
        return theme.empty_figure()
    q = df.groupby("use_case", observed=True)["retention"].describe(percentiles=[0.05, 0.25, 0.5, 0.75, 0.95])
    q = q.sort_values("50%")
    fig = go.Figure()
    for use_case, row in q.iterrows():
        if focus:
            color = theme.DIRECT if use_case == focus else theme.OTHER
        else:
            color = theme.DIRECT if use_case == "Direct answers" else theme.OTHER
        fig.add_trace(go.Box(
            y=[use_case], q1=[row["25%"]], median=[row["50%"]], q3=[row["75%"]],
            lowerfence=[row["5%"]], upperfence=[row["95%"]], mean=[row["mean"]],
            orientation="h", name=str(use_case), marker_color=color, line=dict(color=color),
            fillcolor=_rgba(color, 0.35), boxmean=True, showlegend=False,
            hovertemplate=(f"<b>{use_case}</b><br>Median {row['50%']:.1f} · mean {row['mean']:.1f}"
                           f"<br>Middle 50%: {row['25%']:.1f}–{row['75%']:.1f}"
                           f"<br>n = {int(row['count']):,}<extra></extra>"),
        ))
    spread = q["50%"].max() - q["50%"].min()
    theme.titled(fig, 
                 "Skill retention box plots per use case",
                 f"Medians differ by {spread:.1f} points across use cases. Click a use case to focus.",
                 )
    fig.update_xaxes(title="Skill retention (0–100)", range=[0, 100])
    fig.update_yaxes(title=None, categoryorder="array", categoryarray=list(q.index), showgrid=False)
    return fig


def interaction_heatmap(df: pd.DataFrame, focus: str | None = None) -> go.Figure:
    """Mean retention per hours band x use case on a diverging scale centred on the overall mean."""
    if df.empty:
        return theme.empty_figure()
    overall = df["retention"].mean()
    t = stats.mean_table(df, ["use_case", "hours_band"], "retention")
    z = t.pivot(index="use_case", columns="hours_band", values="mean")
    n = t.pivot(index="use_case", columns="hours_band", values="n").reindex_like(z)
    z = z.where(n >= MIN_CELL)
    order = df.groupby("use_case", observed=True)["retention"].median().sort_values().index
    z, n = z.reindex(order), n.reindex(order)

    dev = (z - overall).abs().max().max()
    dev = 10 if not np.isfinite(dev) or dev == 0 else dev
    text = z.map(lambda v: "" if pd.isna(v) else f"{v:.0f}")
    fig = go.Figure(go.Heatmap(
        z=z.values, x=[str(c) for c in z.columns], y=[str(i) for i in z.index],
        zmid=overall, zmin=overall - dev, zmax=overall + dev, colorscale=theme.DIVERGING,
        text=text.values, texttemplate="%{text}", textfont=dict(size=11),
        customdata=np.nan_to_num(n.values).astype(int), xgap=2, ygap=2,
        colorbar=dict(title=dict(text="Mean<br>retention", font=dict(size=11)), thickness=12, len=0.8),
        hovertemplate="%{y}, %{x} h/week<br>Mean retention %{z:.1f}<br>n = %{customdata:,}<extra></extra>",
    ))
    if focus is not None and focus in list(z.index):
        idx = list(z.index).index(focus)
        fig.add_shape(type="rect", xref="paper", x0=0, x1=1, y0=idx - 0.5, y1=idx + 0.5,
                      line=dict(color=theme.INK, width=2.5), fillcolor="rgba(0,0,0,0)", layer="above")
    theme.titled(fig, "Mean retention per use case × weekly hours",
                 f"Overall mean retention = {overall:.1f}, values higher are blue and lower are orange. "
                 f"Cells with fewer than {MIN_CELL} students are left blank.")
    fig.update_xaxes(title="Weekly GenAI hours", type="category")
    fig.update_yaxes(title=None, showgrid=False)
    return fig


def skill_small_multiples(df: pd.DataFrame) -> go.Figure:
    """One panel per prompt-skill level, each with the same hours-vs-retention trend."""
    if df.empty:
        return theme.empty_figure()
    levels = [lv for lv in ORDERS["prompt_skill"] if (df["prompt_skill"] == lv).any()]
    fig = make_subplots(rows=1, cols=len(levels), shared_yaxes=True, subplot_titles=levels,
                        horizontal_spacing=0.04)
    everyone = _trend(df)
    for i, level in enumerate(levels, start=1):
        sub = df[df["prompt_skill"] == level]
        t = _trend(sub)
        c = theme.SKILL_COLORS[level]
        fig.add_trace(go.Scatter(x=everyone["x"], y=everyone["mean"], mode="lines",
                                    line=dict(color=theme.OTHER, dash="dot", width=2), name="All students",
                                    legendgroup="all", legendrank=len(levels) + 1,
                                    showlegend=(i == 1), hoverinfo="skip"), row=1, col=i)
        fig.add_trace(go.Scatter(
            x=np.concatenate([t["x"], t["x"][::-1]]), y=np.concatenate([t["q3"], t["q1"][::-1]]),
            mode="lines", fill="toself", fillcolor=_rgba(c, 0.25), line=dict(width=0), hoverinfo="skip",
            showlegend=False), row=1, col=i)
        fig.add_trace(go.Scatter(
            x=t["x"], y=t["mean"], mode="lines+markers", line=dict(color=c, width=3), marker=dict(size=6),
            name=level, showlegend=True, legendgroup=level, legendrank=i, customdata=t["n"],
            hovertemplate=f"{level}<br>%{{x}} h/week: mean %{{y:.1f}}<br>n = %{{customdata:,}}<extra></extra>",
        ), row=1, col=i)
        fig.add_annotation(text=f"mean {sub['retention'].mean():.1f}", x=0.02, y=0.04,
                           xref=f"x{'' if i == 1 else i} domain", yref=f"y{'' if i == 1 else i} domain",
                           showarrow=False, font=dict(color=c, size=12), xanchor="left")
    means = df.groupby("prompt_skill", observed=True)["retention"].mean()
    theme.titled(fig,
                 f"Mean skill retention per 5-hour band by prompting skill level",
                 f"Advanced prompters retain more at every usage level "
                 f"({means.get('Advanced', np.nan):.0f} vs. {means.get('Beginner', np.nan):.0f} for beginners); band = middle 50%."
                 if means.get("Advanced", 0) > means.get("Beginner", 0)
                 else "Prompt skill and retention, by usage level; band = middle 50%."
                )
    fig.update_xaxes(range=[0, 40], title_text="Weekly GenAI hours")
    fig.update_yaxes(range=[0, 100])
    fig.update_yaxes(title_text="Skill retention", row=1, col=1)
    fig.update_layout(
        legend=dict(orientation="h", x=0, xanchor="left", y=1.14, yanchor="bottom",
                    title=dict(text="Prompt skill: ", font=dict(size=12, color=theme.MUTED)),
                    font=dict(size=12, color=theme.INK), itemwidth=40, traceorder="normal"),
        margin=dict(t=70),
    )
    return fig
