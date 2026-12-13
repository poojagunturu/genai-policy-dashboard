import numpy as np
import pandas as pd
import pytest

from dashboard import data, stats


def test_prepare_renames_labels_and_orders(raw):
    df, report = data.prepare(raw)
    assert report.ok
    assert report.rows == len(raw)
    assert set(df["use_case"].cat.categories) >= {"Direct answers", "Drafting"}
    assert list(df["prompt_skill"].cat.categories) == ["Beginner", "Intermediate", "Advanced"]
    assert list(df["burnout"].cat.categories) == ["Low", "Medium", "High"]
    assert set(df["policy"].unique()) <= set(data.ORDERS["policy"])
    assert set(df["paid_label"].unique()) <= {"Paid", "Free"}


def test_derived_fields(raw):
    df, _ = data.prepare(raw)
    assert np.allclose(df["gpa_change"], df["gpa_post"] - df["gpa_pre"])
    assert df["hours_band"].notna().all()  # 40-hour students land in the last band
    assert df.loc[df["ai_hours"] >= 30, "hours_band"].eq("30–40").all()
    assert df["direct_answer"].sum() == (df["use_case"] == "Direct answers").sum()


def test_paid_strings_are_parsed(raw):
    raw = raw.assign(Paid_Subscription=raw["Paid_Subscription"].map({True: "True", False: "False"}))
    df, _ = data.prepare(raw)
    assert df["paid"].dtype == bool


def test_missing_column_raises(raw):
    with pytest.raises(ValueError):
        data.prepare(raw.drop(columns=["Skill_Retention_Score"]))


def test_report_flags_problems(raw):
    raw.loc[0, "Skill_Retention_Score"] = 150
    raw.loc[1, "Student_ID"] = raw.loc[2, "Student_ID"]
    _, report = data.prepare(raw)
    assert report.out_of_range["retention"] == 1
    assert report.duplicate_ids == 1
    assert not report.ok


def test_apply_filters(raw):
    df, _ = data.prepare(raw)
    out = data.apply_filters(df, majors=["STEM"], policies=["Strict ban"])
    assert set(out["major"]) == {"STEM"} and set(out["policy"]) == {"Strict ban"}
    assert len(data.apply_filters(df)) == len(df)


def test_wilson_ci_known_value():
    low, high = stats.wilson_ci(50, 100)
    assert low == pytest.approx(0.4038, abs=1e-3)
    assert high == pytest.approx(0.5962, abs=1e-3)


def test_share_table_rows_sum_to_one(raw):
    df, _ = data.prepare(raw)
    t = stats.share_table(df, "policy", "use_case")
    assert np.allclose(t.groupby("policy", observed=True)["share"].sum(), 1.0)


def test_binned_trend_iqr_contains_median(raw):
    df, _ = data.prepare(raw)
    t = stats.binned_trend(df, "hours_band", "retention")
    assert (t["q1"] <= t["median"]).all() and (t["median"] <= t["q3"]).all()
    assert t["n"].sum() == len(df)


def test_density_integrates_to_one():
    values = np.random.default_rng(1).normal(10, 2, 5000)
    grid = np.linspace(0, 20, 401)
    dens = stats.density_curve(values, grid)
    assert np.trapezoid(dens, grid) == pytest.approx(1.0, abs=0.02)
