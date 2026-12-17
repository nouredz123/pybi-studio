# PyBI Studio

A Power BI-style data exploration tool for non-programmers. A **Python** backend (FastAPI, pandas, scikit-learn, Plotly)
does all data work; a **Next.js** interface drives it. Everything runs locally.

## Requirements
- Python 3.10+ and Node.js 18+

## Run it
**Mac / Linux:** `./run.sh`  **Windows:** double-click `run.bat`

Then open http://localhost:3000. (The script installs dependencies, starts the API on port 8000 and the UI on port 3000.)

Manual start, in two terminals:
```
cd backend  && pip install -r requirements.txt && python -m uvicorn main:app --port 8000
cd frontend && npm install && npm run dev
```
If the API runs elsewhere, set `NEXT_PUBLIC_API_URL` before starting the frontend.

## Using the app
1. **Load data** - drop a CSV/TSV/Excel/JSON file, or open a demo dataset (retail sales, student performance, machine failures).
2. **Inspect** - quality score, missing values, duplicates, outliers, per-column statistics, sortable preview, plain-language suggestions.
3. **Prepare** - fill/remove missing values, remove duplicates, remove or cap outliers, change types, calculated columns, rename, delete, filter rows. Undo, restore the original, download CSV/Excel.
4. **Explore** - 9 chart types (bar, line, area, scatter + trend line, histogram, box, pie, heatmap, correlation), aggregation, colour split, date grouping, top-N, sorting, filters, summary indicators.
5. **Dashboard** - pin charts and indicators, reorder, resize, apply global filters; export a standalone **HTML report** (works offline), print to PDF, save/open the layout as JSON.
6. **Predict** - pick a target column; the app picks classification or regression, trains linear / tree / forest models, and reports accuracy vs. a naive baseline, cross-validation, confusion matrix or actual-vs-predicted plot, feature importance, and plain-language notes. A form lets you try your own inputs.

## Tests
```
pip install -r backend/requirements.txt pytest httpx
pytest -s tests
```
Runs the full workflow (upload, quality, cleaning, all chart types, KPIs, filters, ML, export) on three different datasets and a user-style CSV.
`tests/e2e_browser.py` is an optional Playwright click-through (needs the app running).

## Layout
```
backend/   main.py (API) profiling.py cleaning.py charts.py ml.py samples.py
frontend/  app/page.js  components/*Tab.js  components/Plot.js  lib/api.js
docs/      REPORT.md  test_evidence.txt  screenshots/
tests/     test_api.py  e2e_browser.py
```
