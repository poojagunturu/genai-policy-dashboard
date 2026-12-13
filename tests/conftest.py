"""Test fixtures. ``make_raw`` builds a small random frame in the Kaggle CSV's raw format,
so the tests run without downloading the dataset. It is NOT a stand-in for the real data."""

from __future__ import annotations

import numpy as np
import pandas as pd
import pytest


def make_raw(n: int = 2000, seed: int = 0) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    pre = rng.uniform(1.2, 4.0, n).round(3)
    return pd.DataFrame({
        "Student_ID": np.arange(100001, 100001 + n),
        "Major_Category": rng.choice(["STEM", "Business", "Humanities", "Medical", "Arts"], n),
        "Year_of_Study": rng.choice(["Freshman", "Sophomore", "Junior", "Senior", "Graduate"], n),
        "Pre_Semester_GPA": pre,
        "Post_Semester_GPA": np.clip(pre + rng.normal(0.2, 0.3, n), 1.0, 4.0).round(3),
        "Weekly_GenAI_Hours": np.clip(rng.exponential(8.4, n), 0, 40).round(2),
        "Primary_Use_Case": rng.choice(["Copywriting/Drafting", "Summarizing_Reading", "Debugging/Troubleshooting",
                                        "Ideation", "Direct_Answer_Generation"], n),
        "Prompt_Engineering_Skill": rng.choice(["Beginner", "Intermediate", "Advanced"], n),
        "Tool_Diversity": rng.integers(1, 6, n),
        "Paid_Subscription": rng.choice([True, False], n, p=[0.42, 0.58]),
        "Traditional_Study_Hours": rng.uniform(1, 36, n).round(2),
        "Perceived_AI_Dependency": rng.integers(1, 11, n),
        "Institutional_Policy": rng.choice(["Allowed_With_Citation", "Strictly_Ban", "Actively_Encouraged"], n),
        "Anxiety_Level_During_Exams": rng.integers(1, 11, n),
        "Skill_Retention_Score": np.clip(rng.normal(76, 12, n), 10, 100).round(2),
        "Burnout_Risk_Level": rng.choice(["Low", "Medium", "High"], n),
    })


@pytest.fixture
def raw() -> pd.DataFrame:
    return make_raw()
