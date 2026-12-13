"""Small, tested statistical helpers used by the figures."""

from __future__ import annotations

import numpy as np
import pandas as pd

Z95 = 1.959964


def wilson_ci(successes: np.ndarray | float, n: np.ndarray | float, z: float = Z95):
    """Wilson score interval for a proportion. Returns (low, high); NaN where n == 0."""
    successes = np.asarray(successes, dtype=float)
    n = np.asarray(n, dtype=float)
    with np.errstate(divide="ignore", invalid="ignore"):
        p = successes / n
        denom = 1 + z**2 / n
        centre = (p + z**2 / (2 * n)) / denom
        half = z * np.sqrt(p * (1 - p) / n + z**2 / (4 * n**2)) / denom
    return centre - half, centre + half


def proportion_table(df: pd.DataFrame, by: str, flag: str) -> pd.DataFrame:
    """Share of rows where ``flag`` is 1, per group of ``by``, with a 95% Wilson interval."""
    g = df.groupby(by, observed=True)[flag].agg(successes="sum", n="count").reset_index()
    g["share"] = g["successes"] / g["n"]
    g["low"], g["high"] = wilson_ci(g["successes"], g["n"])
    return g


def mean_table(df: pd.DataFrame, by: list[str] | str, value: str) -> pd.DataFrame:
    """Mean of ``value`` per group with n and a normal-approximation 95% interval."""
    g = df.groupby(by, observed=True)[value].agg(mean="mean", sd="std", n="count").reset_index()
    se = g["sd"] / np.sqrt(g["n"])
    g["low"] = g["mean"] - Z95 * se
    g["high"] = g["mean"] + Z95 * se
    return g


def binned_trend(df: pd.DataFrame, band: str, value: str) -> pd.DataFrame:
    """Per band: mean, median, interquartile range and n of ``value`` (for trend line + IQR band)."""
    grouped = df.groupby(band, observed=True)[value]
    out = grouped.agg(mean="mean", median="median", n="count")
    out["q1"] = grouped.quantile(0.25)
    out["q3"] = grouped.quantile(0.75)
    return out.reset_index()


def share_table(df: pd.DataFrame, by: str, category: str) -> pd.DataFrame:
    """Within each group of ``by``, the share of rows in each ``category`` (rows sum to 1)."""
    counts = df.groupby([by, category], observed=True).size().rename("n").reset_index()
    counts["share"] = counts["n"] / counts.groupby(by, observed=True)["n"].transform("sum")
    return counts


def density_curve(values: np.ndarray, grid: np.ndarray, bandwidth: float | None = None,
                  bounds: tuple[float, float] | None = None) -> np.ndarray:
    """Gaussian kernel density of ``values`` evaluated on ``grid`` (area integrates to 1).

    Uses a fine histogram convolved with a Gaussian kernel, which is fast for 50,000 points
    and visually identical to an exact KDE at dashboard resolution. If ``bounds`` is given
    (e.g. hours cannot go below 0), the data are reflected at the bounds so the curve does
    not dip artificially at the edges.
    """
    values = np.asarray(values, dtype=float)
    values = values[np.isfinite(values)]
    if values.size < 2:
        return np.zeros_like(grid, dtype=float)
    if bandwidth is None:  # Silverman's rule of thumb
        sd = values.std(ddof=1)
        iqr = np.subtract(*np.percentile(values, [75, 25]))
        spread = min(sd, iqr / 1.349) if iqr > 0 else sd
        bandwidth = 0.9 * spread * values.size ** (-0.2) if spread > 0 else 1.0
    n_obs = values.size
    if bounds is not None:
        lo, hi = bounds
        values = np.concatenate([values, 2 * lo - values, 2 * hi - values])
    step = grid[1] - grid[0]
    edges = np.append(grid - step / 2, grid[-1] + step / 2)
    hist, _ = np.histogram(values, bins=edges)
    half = int(np.ceil(4 * bandwidth / step))
    kx = np.arange(-half, half + 1) * step
    kernel = np.exp(-0.5 * (kx / bandwidth) ** 2)
    kernel /= kernel.sum()
    smooth = np.convolve(hist, kernel, mode="same")
    return smooth / (n_obs * step)
