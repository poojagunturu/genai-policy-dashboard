"""Overview: who is in the data and how much they use AI."""

from __future__ import annotations

import numpy as np
import pandas as pd
import plotly.graph_objects as go

from .. import theme


def kpis(df: pd.DataFrame) -> list[tuple[str, str]]:
    """(value, label) pairs for the headline number tiles."""
    if df.empty:
        return [("0", "students match the filters")]
    return [
        (f"{len(df):,}", "students"),
        (f"{df['ai_hours'].mean():.1f} h", "average weekly AI use"),
        (f"{df['paid'].mean():.0%}", "pay for an AI subscription"),
        (f"{df['direct_answer'].mean():.0%}", "mainly use AI for direct answers"),
        (f"{df['retention'].mean():.1f}", "average skill retention (0–100)"),
    ]


def hours_histogram(df: pd.DataFrame) -> go.Figure:
    if df.empty:
        return theme.empty_figure()
    under10 = (df["ai_hours"] < 10).mean()
    over25 = (df["ai_hours"] >= 25).mean()
    fig = go.Figure(go.Histogram(
        x=df["ai_hours"], xbins=dict(start=0, end=40, size=1), marker=dict(color=theme.PAID, line=dict(width=0)),
        hovertemplate="%{x} h/week: %{y:,} students<extra></extra>",
    ))
    fig.add_vrect(x0=25, x1=40, fillcolor=theme.DIRECT, opacity=0.07, line_width=0,
                  annotation_text=f"heavy users (25+ h): {over25:.1%}", annotation_position="top left",
                  annotation_font=dict(size=11, color=theme.DIRECT))
    theme.titled(fig, f"{under10:.0%} of students use AI less than 10 hours a week; few use it heavily",
                 "Students per 1-hour bin of weekly GenAI use. Results for heavy users rest on fewer students.")
    fig.update_xaxes(title="Weekly GenAI hours", range=[0, 40])
    fig.update_yaxes(title="Students", rangemode="tozero")
    fig.update_layout(bargap=0.08)
    return fig
