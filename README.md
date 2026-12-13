# Gen AI Usage Trends to Inform AI Use Policy in Higher Education

An interactive Python dashboard (Dash + Plotly) that explores how students' generative-AI use relates to
skill retention, wellbeing and institutional AI policy. It answers the three questions in the project
proposal:

1. **Retention:** To what extent do weekly AI usage, purpose of use and prompt-engineering skill relate to
   students' skill retention?
2. **Subscriptions:** Do paid AI subscriptions go with better outcomes, enough for colleges to consider
   providing them?
3. **Policy:** Is a strict AI-use policy enough to regulate AI usage?

> **The data is synthetic.** The 50,000 records come from a generated Kaggle dataset, so every pattern
> reflects how the data was generated, not real student behaviour. The dashboard is a prototype of the
> evidence a university would want before writing a GenAI policy, ready to run on real survey data with
> the same columns.

## How to run

Requires Python 3.10 or newer.

```bash
# 1. Create a virtual environment and install dependencies
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt

# 2. Download the dataset from Kaggle and save it as data/ai_student_impact_dataset.csv
#    https://www.kaggle.com/datasets/laveshjadon/ai-impact-on-students

# 3. Start the dashboard, then open http://127.0.0.1:8050 in a browser
python app.py
```

Options: `python app.py --data path/to/file.csv --port 8060 --debug`

## Example usage

* **Q1:** Click **Direct answers** in the box plot. The density chart and heatmap focus on that use case,
  showing how retention changes with weekly hours. Switch **Prompt skill** to *Beginner* to see whether
  the pattern holds for beginners only.
* **Q2:** Set **Weekly AI use** to *High (15+ h)* and read the summary dumbbell: do paid users do better
  than free users among heavy users?
* **Q3:** Click the **Strict ban** bar to highlight it, then switch the box plot to *Weekly AI hours* to
  check whether a ban lowers usage.
* **Filters** at the top (major, year of study, policy) apply to every chart.

Save every chart as a PNG for the report or slides:

```bash
python export_figures.py          # writes figures/*.png (needs kaleido + Chrome)
```

Run the tests:

```bash
pytest
```

## Dependencies

`dash`, `plotly`, `pandas`, `numpy`; `kaleido` (optional, for PNG export); `pytest` (tests).
Exact minimum versions are in `requirements.txt`.

## Project structure

```
app.py                  Entry point: loads data, builds layout, registers callbacks
export_figures.py       Saves every chart as a PNG
dashboard/
  data.py               Loading, validation, readable labels, ordinal order, derived fields, filters
  stats.py              Binned trends with IQR, Wilson intervals, mean CIs, shares, density curves
  theme.py              One colour system (colour-blind safe) and the Plotly template
  layout.py             Page structure: header, filters, one section per question, About & limitations
  callbacks.py          Filtering, section controls and linked click-to-focus views
  figures/              One module per section: overview.py, q1.py, q2.py, q3.py
assets/style.css        Page styling (Dash loads it automatically)
tests/                  pytest tests for the data and statistics code
data/                   Put the Kaggle CSV here
```

## Architecture

```
CSV ──> data.load() ──> clean DataFrame (cached in memory)
                           │
 user controls ──> callbacks.py ──> apply_filters() ──> figures/*.py ──> Plotly figures + HTML titles
 (filters, toggles,                                         │
  clicks on charts)                                     stats.py, theme.py
```

The data is loaded once at start-up. Every interaction re-filters the in-memory DataFrame and rebuilds
only the charts in the affected section. Chart titles are written as findings and are computed from the
filtered data, so they stay true when the filters change.

## Design decisions

| Choice | Why |
| --- | --- |
| One colour per meaning across the dashboard (vermillion = direct answers, blue = paid, grey = free or context) | Consistent encoding between sections; colour-blind-safe hues; every colour is also labelled |
| Ordinal fields in natural order with single-hue ramps (skill: green, burnout: purple) | Ordinal data needs order and a lightness ramp, not unrelated hues |
| Bars and 100% stacked bars start at 0 | Bar length must be proportional to value |
| Dumbbell rows on each measure's full scale, with the paid − free gap printed | Zooming in would make tiny differences look large |
| Heatmap uses a diverging scale centred on the overall mean | The mean is a meaningful midpoint; cells with fewer than 30 students are hidden |
| Density + binned mean + IQR band instead of a 50,000-point scatter | Shows the trend and the spread without overplotting |
| Sample size (n) in every tooltip; 95% intervals on group comparisons | Shows how much each value can be trusted |

## Limitations

* Synthetic data: patterns reflect the generator, not students.
* Cross-sectional data: no causal claims.
* Prompt skill, anxiety and dependency are self-reported.
* Few students use AI 25+ hours a week, so estimates for heavy users are less stable.

## Data source

Lavesh Jadon, "Impact of AI on Students", Kaggle, CC0 Public Domain.
https://www.kaggle.com/datasets/laveshjadon/ai-impact-on-students
