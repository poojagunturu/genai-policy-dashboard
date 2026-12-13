"""Load, validate and prepare the 'Impact of AI on Students' dataset.

The raw Kaggle CSV uses machine-style category names (e.g. ``Direct_Answer_Generation``).
This module renames columns to short snake_case names, maps categories to readable labels,
puts ordinal fields in their natural order, and adds the derived fields the dashboard uses.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

import numpy as np
import pandas as pd

DEFAULT_CSV = Path(__file__).resolve().parent.parent / "data" / "ai_student_impact_dataset.csv"

# Raw column -> short name used throughout the code.
COLUMNS = {
    "Student_ID": "student_id",
    "Major_Category": "major",
    "Year_of_Study": "year",
    "Pre_Semester_GPA": "gpa_pre",
    "Post_Semester_GPA": "gpa_post",
    "Weekly_GenAI_Hours": "ai_hours",
    "Primary_Use_Case": "use_case",
    "Prompt_Engineering_Skill": "prompt_skill",
    "Tool_Diversity": "tool_diversity",
    "Paid_Subscription": "paid",
    "Traditional_Study_Hours": "study_hours",
    "Perceived_AI_Dependency": "ai_dependency",
    "Institutional_Policy": "policy",
    "Anxiety_Level_During_Exams": "anxiety",
    "Skill_Retention_Score": "retention",
    "Burnout_Risk_Level": "burnout",
}

USE_CASE_LABELS = {
    "Direct_Answer_Generation": "Direct answers",
    "Copywriting/Drafting": "Drafting",
    "Summarizing_Reading": "Summarizing",
    "Debugging/Troubleshooting": "Debugging",
    "Ideation": "Ideation",
}
POLICY_LABELS = {
    "Strictly_Ban": "Strict ban",
    "Strict_Ban": "Strict ban",
    "Allowed_With_Citation": "Allowed with citation",
    "Actively_Encouraged": "Actively encouraged",
}

# Natural orders for ordinal fields (and a fixed order for nominal ones, so every chart agrees).
ORDERS: dict[str, list[str]] = {
    "prompt_skill": ["Beginner", "Intermediate", "Advanced"],
    "burnout": ["Low", "Medium", "High"],
    "year": ["Freshman", "Sophomore", "Junior", "Senior", "Graduate"],
    "policy": ["Strict ban", "Allowed with citation", "Actively encouraged"],
    "use_case": ["Direct answers", "Summarizing", "Drafting", "Debugging", "Ideation"],
    "major": ["Arts", "Business", "Humanities", "Medical", "STEM"],
    "paid_label": ["Paid", "Free"],
    "usage_level": ["Low (<5 h)", "Medium (5–15 h)", "High (15+ h)"],
}

# Weekly-hours bands used for the heatmap and binned trends. The last band is open-ended
# because few students report more than 30 hours a week.
HOUR_EDGES = [0, 5, 10, 15, 20, 25, 30, np.inf]
HOUR_LABELS = ["0–5", "5–10", "10–15", "15–20", "20–25", "25–30", "30–40"]

USAGE_EDGES = [0, 5, 15, np.inf]

EXPECTED_RANGES = {
    "gpa_pre": (0.0, 4.0),
    "gpa_post": (0.0, 4.0),
    "ai_hours": (0.0, 40.0),
    "retention": (0.0, 100.0),
    "anxiety": (1, 10),
    "ai_dependency": (1, 10),
}


@dataclass
class DataReport:
    """What happened during loading, shown on the About tab and printed by the CLI check."""

    rows: int
    missing_values: int
    duplicate_ids: int
    out_of_range: dict[str, int] = field(default_factory=dict)
    unknown_categories: dict[str, list[str]] = field(default_factory=dict)

    @property
    def ok(self) -> bool:
        return (
            self.missing_values == 0
            and self.duplicate_ids == 0
            and not any(self.out_of_range.values())
            and not self.unknown_categories
        )


def _to_bool(series: pd.Series) -> pd.Series:
    if series.dtype == bool:
        return series
    return series.astype(str).str.strip().str.lower().map({"true": True, "false": False, "1": True, "0": False})


def prepare(raw: pd.DataFrame) -> tuple[pd.DataFrame, DataReport]:
    """Clean a raw dataframe and add derived fields. Returns the clean frame and a report."""
    missing_cols = set(COLUMNS) - set(raw.columns)
    if missing_cols:
        raise ValueError(f"CSV is missing expected columns: {sorted(missing_cols)}")

    df = raw[list(COLUMNS)].rename(columns=COLUMNS).copy()

    report = DataReport(
        rows=len(df),
        missing_values=int(df.isna().sum().sum()),
        duplicate_ids=int(df["student_id"].duplicated().sum()),
    )
    for col, (lo, hi) in EXPECTED_RANGES.items():
        report.out_of_range[col] = int(((df[col] < lo) | (df[col] > hi)).sum())

    # Readable labels.
    for col, mapping in (("use_case", USE_CASE_LABELS), ("policy", POLICY_LABELS)):
        unknown = sorted(set(df[col].dropna().unique()) - set(mapping))
        if unknown:
            report.unknown_categories[col] = unknown
        df[col] = df[col].map(mapping).fillna(df[col])

    df["paid"] = _to_bool(df["paid"])
    df["paid_label"] = np.where(df["paid"], "Paid", "Free")

    # Derived fields.
    df["gpa_change"] = df["gpa_post"] - df["gpa_pre"]
    df["hours_band"] = pd.cut(df["ai_hours"], HOUR_EDGES, labels=HOUR_LABELS, right=False, include_lowest=True)
    df["usage_level"] = pd.cut(df["ai_hours"], USAGE_EDGES, labels=ORDERS["usage_level"], right=False)
    df["high_burnout"] = (df["burnout"] == "High").astype(float)
    df["direct_answer"] = (df["use_case"] == "Direct answers").astype(float)

    for col, order in ORDERS.items():
        if col in df:
            extra = [v for v in df[col].dropna().unique() if v not in order]
            df[col] = pd.Categorical(df[col], categories=order + sorted(map(str, extra)), ordered=True)

    return df, report


def load(path: str | Path = DEFAULT_CSV) -> tuple[pd.DataFrame, DataReport]:
    """Read the Kaggle CSV from ``path`` and prepare it."""
    path = Path(path)
    if not path.exists():
        raise FileNotFoundError(
            f"Dataset not found at {path}.\n"
            "Download 'ai_student_impact_dataset.csv' from "
            "https://www.kaggle.com/datasets/laveshjadon/ai-impact-on-students "
            "and save it in the data/ folder (or pass --data PATH)."
        )
    return prepare(pd.read_csv(path))


def apply_filters(
    df: pd.DataFrame,
    majors: list[str] | None = None,
    years: list[str] | None = None,
    policies: list[str] | None = None,
) -> pd.DataFrame:
    """Return the rows matching the global filters. ``None`` or an empty list means 'all'."""
    mask = pd.Series(True, index=df.index)
    for col, values in (("major", majors), ("year", years), ("policy", policies)):
        if values:
            mask &= df[col].isin(values)
    return df[mask]
