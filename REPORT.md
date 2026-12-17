# PyBI Studio - Technical Report
Data Visualization | ING4 | Open-ended practical project

## 1. Problem
Business, education and engineering teams hold data in spreadsheets but often cannot code. Typical failure points: they cannot tell whether the data is trustworthy, cleaning is manual and unrecorded, charts need a specialist, and machine learning feels opaque. PyBI Studio is a local, Power BI-inspired application that takes a non-programmer from a raw file to a cleaned dataset, interactive charts, a shareable dashboard and an understandable prediction model, with no code changes between datasets.

## 2. Design choices and justification
| Decision | Reason |
|---|---|
| Guided left-hand workflow (Load, Inspect, Prepare, Explore, Dashboard, Predict) | Mirrors the real analyst process; each step answers one question and non-programmers always know what comes next. |
| Python backend, Next.js UI | Python (pandas, scikit-learn, Plotly) is the best ecosystem for data work and meets the "Python application" requirement; Next.js gives a responsive, familiar browser UI. A thin JSON API keeps them independent. |
| Charts described by a declarative *spec* (type, x, y, colour, aggregation, filters) | The same spec drives the live preview, the dashboard, saved layouts and the HTML export, so there is one rendering path and layouts are portable JSON. |
| Server-side aggregation and filtering | Keeps the browser light and gives identical results in the app and in exported reports. |
| Data-type inference from content, not from the file | Lets the UI show only valid options (e.g. numeric columns for a scatter plot) and removes the need for configuration per dataset. |
| Non-destructive preparation with undo, restore and a step log | Analysts can experiment safely; the log documents what was changed. |
| Quality score plus plain-language suggestions | Turns statistics into actions ("fill with the median", "review outliers"). |
| ML uses three simple models, a naive baseline, cross-validation and permutation importance | Understandable results: "correct 88% vs 88% for guessing" exposes a weak model honestly; permutation importance works for every model on the original columns; leakage warning at near-perfect scores. |
| Errors are returned as readable messages (HTTP 400) | Invalid choices (e.g. mean of text) explain the problem instead of crashing. |

## 3. Architecture
```
Browser (Next.js, React)  --JSON/HTTP-->  FastAPI (main.py)
  Load | Inspect | Prepare                   profiling.py  types, quality report
  Explore | Dashboard | Predict             cleaning.py   10 preparation operations
  Plotly.js renders figure JSON             charts.py     filters, KPIs, 9 chart types
                                            ml.py         pipeline, metrics, explanations
                                            in-memory dataset store with undo history
```
Datasets live in server memory (single-user, local use). Dashboards are stored in browser localStorage per dataset and can be saved to a `.pybi.json` file.

## 4. Implemented functions
- **Loading:** CSV/TSV (delimiter and encoding detected), Excel, JSON, 3 built-in demo datasets.
- **Quality:** missing cells, duplicates, IQR outliers, per-column statistics, 0-100 score, suggestions.
- **Preparation:** fill missing (median, mean, mode, constant, zero, forward/back fill), drop rows, drop duplicates, remove/cap outliers, convert types, calculated columns, rename, delete columns, row filters, undo/reset, CSV/Excel download.
- **Visualisation:** bar, line, area, scatter with trend line and correlation r, histogram, box, pie/donut, heatmap, correlation matrix; aggregations (sum, mean, median, min, max, count, distinct); colour split; date grouping; sort and top-N; categorical, numeric-range, date-range and text filters; summary indicators.
- **Dashboard/report:** pin, reorder, resize, global filters, standalone offline HTML export, print to PDF, save/open layout.
- **Machine learning:** automatic classification/regression, linear/tree/forest, imputation + scaling + one-hot encoding, date expansion, held-out test set, baseline, 5-fold cross-validation, confusion matrix or actual-vs-predicted, feature importance, plain-language notes, interactive prediction form.

## 5. Evidence on different datasets
Automated tests (`pytest -s tests`, 5 passed) run the same code on three unrelated datasets and a freshly uploaded CSV with no source changes. Full output: `docs/test_evidence.txt`; screenshots: `docs/screenshots/`.

| Dataset | Domain | Quality before -> after cleaning | Prediction task | Result |
|---|---|---|---|---|
| Retail sales (1,515 x 9) | Business | 94 -> 97 (15 duplicates, 85 missing removed) | Regression: revenue | R2 = 0.72; error 146 vs 667 for the naive average |
| Student performance (800 x 8) | Education | 95 -> 97 (70 missing filled) | Classification: passed | 100% accuracy vs 82% naive; app warns of leakage because `final_score` determines `passed` |
| Machine failures (1,200 x 7) | Engineering | 88 -> 90 (85 missing filled) | Classification: failure | 88% accuracy vs 88% naive; app states the model barely beats guessing; vibration, machine type and hours rank highest |

Other checks: all 9 chart types render on every dataset; filters and indicators work; invalid requests (scatter of a text column, mean of text, unsupported file type) return clear errors; HTML export contains the charts and works offline; a browser click-through (Playwright) covered load, prepare, chart, pin, train, predict and export.

## 6. Limitations and future work
Single-user, in-memory storage (no accounts or persistence across restarts); the calculated-column formula uses pandas `eval`, which is acceptable for a local tool but should be sandboxed if hosted; no joins between several datasets; models are intentionally introductory (no hyper-parameter tuning). Natural next steps: multi-table joins, forecasting for time series, saved model export.
