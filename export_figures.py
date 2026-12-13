"""Save every dashboard chart as a PNG (for the report and slides).

    python export_figures.py [--data PATH] [--out figures/]

Uses the full dataset with no filters. Requires the `kaleido` package and a local Chrome/Chromium.
"""

from __future__ import annotations

import argparse
from pathlib import Path

from dashboard.data import DEFAULT_CSV, load
from dashboard.figures import overview, q1, q2, q3
from dashboard.theme import export_title

SIZES = {"wide": (1300, 560), "normal": (900, 560)}


def all_figures(df):
    return {
        "00_overview_hours_histogram": (overview.hours_histogram(df), "wide"),
        "q1a_hours_vs_retention": (q1.hours_vs_retention(df), "wide"),
        "q1b_hours_vs_retention_direct_answers": (q1.hours_vs_retention(df, "Direct answers"), "wide"),
        "q1c_use_case_boxplot": (q1.use_case_box(df), "normal"),
        "q1d_use_case_hours_heatmap": (q1.interaction_heatmap(df), "wide"),
        "q1e_prompt_skill_small_multiples": (q1.skill_small_multiples(df), "wide"),
        "q2a_summary_dumbbell": (q2.summary_dumbbell(df), "wide"),
        "q2b_paid_share_by_major": (q2.paid_share_by(df, "major"), "normal"),
        "q2c_hours_density_paid_vs_free": (q2.hours_density(df), "normal"),
        "q2d_use_case_gap": (q2.use_case_gap(df), "normal"),
        "q2e_burnout_stacked": (q2.burnout_stacked(df), "normal"),
        "q2f_anxiety_distribution": (q2.anxiety_distribution(df), "wide"),
        "q3a_direct_answer_by_policy": (q3.direct_answer_by_policy(df), "normal"),
        "q3b_use_case_mix_by_policy": (q3.use_case_mix_by_policy(df), "wide"),
        "q3c_hours_by_policy": (q3.policy_box(df, "ai_hours"), "wide"),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", default=DEFAULT_CSV)
    parser.add_argument("--out", default="figures")
    args = parser.parse_args()
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    df, _ = load(args.data)
    for name, (fig, size) in all_figures(df).items():
        w, h = SIZES[size]
        export_title(fig).write_image(out / f"{name}.png", width=w, height=h, scale=2)
        print("saved", out / f"{name}.png")


if __name__ == "__main__":
    main()
