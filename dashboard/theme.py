"""One colour system and one Plotly template for every chart.

Each colour has a single meaning across the whole dashboard:

* Vermillion  -> "Direct answers", the use case the story is about
* Blue        -> paid subscription
* Grey        -> free tier, "other", and context marks
* Purple ramp -> burnout risk (Low -> High), an ordinal scale
* Green ramp  -> prompt-engineering skill (Beginner -> Advanced), an ordinal scale

All hues come from colour-blind-safe sets (Okabe-Ito / Tableau Color Blind) and every
colour is backed by a direct label, so nothing relies on colour alone.
"""

from __future__ import annotations

import plotly.graph_objects as go
import plotly.io as pio

INK = "#222222"
MUTED = "#666666"
FAINT = "#E6E6E6"
BACKGROUND = "#F7F7F5"

DIRECT = "#D55E00"
PAID = "#1170AA"
FREE = "#9A9A9A"
OTHER = "#B8B8B8"

PAID_COLORS = {"Paid": PAID, "Free": FREE}
BURNOUT_COLORS = {"Low": "#DADAEB", "Medium": "#9E9AC8", "High": "#54278F"}
SKILL_COLORS = {"Beginner": "#A1D99B", "Intermediate": "#41AB5D", "Advanced": "#006D2C"}
# Context greys for the non-focus use cases in stacked bars, darkest next to the focus segment.
USE_CASE_COLORS = {
    "Direct answers": DIRECT,
    "Summarizing": "#7F7F7F",
    "Drafting": "#9F9F9F",
    "Debugging": "#BFBFBF",
    "Ideation": "#DADADA",
}

# Diverging scale for "above / below the overall mean": blue above, vermillion below.
DIVERGING = [[0.0, "#B5470B"], [0.25, "#E8A27C"], [0.5, "#F4F4F4"], [0.75, "#8DB8DA"], [1.0, "#0F5C99"]]
DENSITY = [[0.0, "#FFFFFF"], [0.15, "#E3E3E3"], [1.0, "#555555"]]

FONT = "Inter, 'Helvetica Neue', Arial, sans-serif"


def _template() -> go.layout.Template:
    t = go.layout.Template()
    t.layout = go.Layout(
        font=dict(family=FONT, size=12, color=INK),
        title=dict(font=dict(size=15, color=INK), x=0, xanchor="left", y=0.97, yanchor="top"),
        paper_bgcolor="white",
        plot_bgcolor="white",
        margin=dict(l=60, r=24, t=64, b=48),
        hoverlabel=dict(bgcolor="white", font=dict(family=FONT, size=12, color=INK), bordercolor=FAINT),
        xaxis=dict(showgrid=False, zeroline=False, linecolor="#BBBBBB", ticks="outside",
                   tickcolor="#BBBBBB", title=dict(font=dict(size=12, color=MUTED))),
        yaxis=dict(showgrid=True, gridcolor="#EFEFEF", zeroline=False, linecolor="#BBBBBB",
                   title=dict(font=dict(size=12, color=MUTED))),
        legend=dict(orientation="h", yanchor="bottom", y=1.0, xanchor="left", x=0,
                    font=dict(size=11, color=MUTED), title=dict(text="")),
        colorway=[PAID, DIRECT, FREE, "#009E73", "#CC79A7", "#E69F00"],
    )
    return t


pio.templates["policy"] = _template()
pio.templates.default = "simple_white+policy"


def titled(fig: go.Figure, title: str, subtitle: str | None = None) -> go.Figure:
    """Attach a finding-style title and a grey subtitle to a figure.

    The text is stored in ``layout.meta`` rather than drawn by Plotly: the page renders it as
    HTML above the chart, where long titles wrap cleanly. ``export_title`` puts it back into the
    figure for static image export.
    """
    fig.update_layout(meta={"title": title, "subtitle": subtitle or ""}, title=None,
                      margin=dict(t=36))
    return fig


def chart_text(fig: go.Figure) -> tuple[str, str]:
    meta = fig.layout.meta or {}
    return meta.get("title", ""), meta.get("subtitle", "")


def export_title(fig: go.Figure) -> go.Figure:
    """Copy the HTML title into the Plotly title, for saving a chart as a PNG for the report."""
    title, subtitle = chart_text(fig)
    text = f"<b>{title}</b>" + (f"<br><span style='font-size:12px;color:{MUTED}'>{subtitle}</span>"
                                if subtitle else "")
    return go.Figure(fig).update_layout(title=dict(text=text), margin=dict(t=90))


def empty_figure(message: str = "No students match these filters.") -> go.Figure:
    fig = go.Figure()
    fig.add_annotation(text=message, showarrow=False, font=dict(color=MUTED, size=13),
                       xref="paper", yref="paper", x=0.5, y=0.5)
    fig.update_xaxes(visible=False)
    fig.update_yaxes(visible=False)
    return fig


def rgba(hex_color: str, alpha: float) -> str:
    """'#1170AA', 0.3 -> 'rgba(17,112,170,0.3)'."""
    h = hex_color.lstrip("#")
    r, g, b = (int(h[i:i + 2], 16) for i in (0, 2, 4))
    return f"rgba({r},{g},{b},{alpha})"

def add_box_tooltip(fig: go.Figure, category: str, stats: "pd.Series", horizontal: bool,
                    fmt: str = "{:.1f}") -> None:
    """Give one box a single, readable tooltip.

    Plotly's own box hover shows a separate label for every statistic (min, q1, median, ...), so the
    box itself is set to ``hoverinfo="skip"`` and an invisible bar spanning the whiskers carries one
    combined tooltip instead. ``stats`` is a row from ``DataFrame.describe(percentiles=[.05, .25, .5,
    .75, .95])``. Clicks on the box still work: they land on the invisible bar, which has the same
    category as the box.
    """
    f = fmt.format
    text = (f"<b>{category}</b><br>"
            f"Median <b>{f(stats['50%'])}</b> · Mean {f(stats['mean'])}<br>"
            f"Middle 50%: {f(stats['25%'])} to {f(stats['75%'])}<br>"
            f"5th–95th percentile: {f(stats['5%'])} to {f(stats['95%'])}<br>"
            f"<span style='color:{MUTED}'>n = {int(stats['count']):,} students</span><extra></extra>")
    low, span = stats["5%"], stats["95%"] - stats["5%"]
    position = dict(y=[category], x=[span], orientation="h") if horizontal else dict(x=[category], y=[span])
    fig.add_trace(go.Bar(**position, base=[low], width=0.6, marker=dict(color="rgba(0,0,0,0)"),
                         hovertemplate=text, showlegend=False, name=str(category)))
    fig.update_layout(barmode="overlay", hoverlabel=dict(align="left"))
