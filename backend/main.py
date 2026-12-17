"""PyBI Studio API: dataset loading, quality profiling, preparation, charts, dashboard export, ML."""
import io
import json
import re
import uuid
from datetime import datetime
from html import escape
from typing import Any, Optional

import pandas as pd
from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse, Response
from pydantic import BaseModel

import cleaning
import charts
import ml
import profiling
import samples

app = FastAPI(title="PyBI Studio API")
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])

STORE: dict = {}
MODELS: dict = {}
MAX_HISTORY = 20


def _register(name: str, df: pd.DataFrame) -> dict:
    did = uuid.uuid4().hex[:8]
    df = profiling.infer_types(df)
    STORE[did] = {"name": name, "df": df, "original": df.copy(), "history": []}
    return _meta(did)


def _get(did: str) -> dict:
    if did not in STORE:
        raise HTTPException(404, "Dataset not found. Load it again.")
    return STORE[did]


def _meta(did: str) -> dict:
    d = _get(did)
    df = d["df"]
    return {"id": did, "name": d["name"], "rows": len(df), "cols": df.shape[1],
            "columns": profiling.column_info(df), "can_undo": bool(d["history"])}


def _wrap(fn):
    try:
        return fn()
    except (charts.SpecError, cleaning.OpError, ml.MLError) as e:
        raise HTTPException(400, str(e))


@app.get("/api/health")
def health():
    return {"status": "ok"}


@app.get("/api/samples")
def list_samples():
    return list(samples.SAMPLES)


@app.post("/api/samples/{name}")
def load_sample(name: str):
    if name not in samples.SAMPLES:
        raise HTTPException(404, "Unknown sample dataset.")
    return _register(name, samples.SAMPLES[name]())


@app.post("/api/upload")
async def upload(file: UploadFile = File(...)):
    raw = await file.read()
    fname = file.filename or "dataset"
    low = fname.lower()
    try:
        if low.endswith((".xlsx", ".xls")):
            df = pd.read_excel(io.BytesIO(raw))
        elif low.endswith(".json"):
            try:
                df = pd.read_json(io.BytesIO(raw))
            except ValueError:
                df = pd.json_normalize(json.loads(raw))
        elif low.endswith((".csv", ".tsv", ".txt")):
            df = None
            for enc in ("utf-8-sig", "latin-1"):
                try:
                    df = pd.read_csv(io.BytesIO(raw), sep=None, engine="python", encoding=enc)
                    break
                except UnicodeDecodeError:
                    continue
            if df is None:
                raise ValueError("Could not decode the file.")
        else:
            raise HTTPException(400, "Unsupported file type. Use CSV, TSV, Excel or JSON.")
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(400, f"Could not read the file: {e}")
    if df.empty or df.shape[1] == 0:
        raise HTTPException(400, "The file contains no data.")
    df.columns = [str(c).strip() or f"column_{i}" for i, c in enumerate(df.columns)]
    return _register(fname.rsplit(".", 1)[0], df)


@app.get("/api/datasets/{did}")
def meta(did: str):
    return _meta(did)


@app.get("/api/datasets/{did}/preview")
def preview(did: str, limit: int = 100, offset: int = 0, sort: Optional[str] = None, desc: bool = False):
    df = _get(did)["df"]
    if sort and sort in df.columns:
        df = df.sort_values(sort, ascending=not desc)
    page = df.iloc[offset: offset + min(limit, 500)]
    return {"columns": list(df.columns), "total": len(df),
            "rows": json.loads(page.to_json(orient="values", date_format="iso", default_handler=str))}


@app.get("/api/datasets/{did}/quality")
def quality(did: str):
    return profiling.quality_report(_get(did)["df"])


class CleanReq(BaseModel):
    op: str
    params: dict = {}


@app.post("/api/datasets/{did}/clean")
def clean(did: str, req: CleanReq):
    d = _get(did)
    new, msg = _wrap(lambda: cleaning.apply_op(d["df"], req.op, req.params))
    d["history"].append(d["df"])
    d["history"] = d["history"][-MAX_HISTORY:]
    d["df"] = new
    return {"message": msg, "meta": _meta(did)}


@app.post("/api/datasets/{did}/undo")
def undo(did: str):
    d = _get(did)
    if not d["history"]:
        raise HTTPException(400, "Nothing to undo.")
    d["df"] = d["history"].pop()
    return {"message": "Undid the last step.", "meta": _meta(did)}


@app.post("/api/datasets/{did}/reset")
def reset(did: str):
    d = _get(did)
    d["history"], d["df"] = [], d["original"].copy()
    return {"message": "Restored the original data.", "meta": _meta(did)}


@app.get("/api/datasets/{did}/download")
def download(did: str, fmt: str = "csv"):
    d = _get(did)
    name = re.sub(r"[^\w.-]+", "_", d["name"]) + "_prepared"
    if fmt == "xlsx":
        buf = io.BytesIO()
        d["df"].to_excel(buf, index=False)
        return Response(buf.getvalue(), media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                        headers={"Content-Disposition": f'attachment; filename="{name}.xlsx"'})
    return Response(d["df"].to_csv(index=False), media_type="text/csv",
                    headers={"Content-Disposition": f'attachment; filename="{name}.csv"'})


class SpecReq(BaseModel):
    spec: dict


@app.post("/api/datasets/{did}/chart")
def chart(did: str, req: SpecReq):
    return _wrap(lambda: charts.build_figure(_get(did)["df"], req.spec))


@app.post("/api/datasets/{did}/kpi")
def kpi(did: str, req: SpecReq):
    return _wrap(lambda: charts.kpi_value(_get(did)["df"], req.spec))


class TrainReq(BaseModel):
    target: str
    features: list
    algorithm: str = "forest"
    task: str = "auto"
    test_size: float = 0.25


@app.post("/api/datasets/{did}/ml/train")
def ml_train(did: str, req: TrainReq):
    df = _get(did)["df"]
    mid, model, result = _wrap(lambda: ml.train(df, req.target, req.features, req.algorithm, req.task,
                                                 min(max(req.test_size, 0.1), 0.5)))
    MODELS[mid] = model
    return result


class PredictReq(BaseModel):
    model_id: str
    values: dict


@app.post("/api/ml/predict")
def ml_predict(req: PredictReq):
    if req.model_id not in MODELS:
        raise HTTPException(404, "Model not found. Train it again.")
    try:
        return ml.predict(MODELS[req.model_id], req.values)
    except Exception as e:
        raise HTTPException(400, f"Prediction failed: {e}")


class ExportReq(BaseModel):
    title: str = "PyBI Studio report"
    items: list
    filters: list = []


def _fmt(v: Any) -> str:
    if v is None:
        return "-"
    if isinstance(v, str):
        return v
    return f"{v:,.0f}" if abs(v) >= 1000 else f"{v:,.2f}".rstrip("0").rstrip(".")


@app.post("/api/datasets/{did}/export/html")
def export_html(did: str, req: ExportReq):
    """Standalone, offline HTML report (Plotly bundled inline) that can be shared by email."""
    import plotly.graph_objects as go
    from plotly.offline import get_plotlyjs
    d = _get(did)
    df = d["df"]
    kpis, figs = [], []
    for it in req.items:
        spec = dict(it.get("spec", {}))
        spec["filters"] = (spec.get("filters") or []) + req.filters
        try:
            if it.get("kind") == "kpi":
                kpis.append((spec.get("label") or spec.get("column") or "Rows", _fmt(charts.kpi_value(df, spec)["value"])))
            else:
                fig = go.Figure(charts.build_figure(df, spec))
                figs.append(fig.to_html(full_html=False, include_plotlyjs=False, config={"displaylogo": False}))
        except charts.SpecError as e:
            figs.append(f'<p class="err">Could not draw "{escape(str(spec.get("title") or spec.get("type")))}": {escape(str(e))}</p>')
    fl = "".join(f"<li>{escape(str(f.get('column')))} {escape(str(f.get('op')))} {escape(str(f.get('value')))}</li>" for f in req.filters)
    html = f"""<!doctype html><html lang="en"><head><meta charset="utf-8"><title>{escape(req.title)}</title>
<style>body{{font-family:Segoe UI,Helvetica,Arial,sans-serif;background:#f3f5f7;color:#14202b;margin:0;padding:32px}}
h1{{margin:0 0 4px}}.meta{{color:#5b6b7a;font-size:13px;margin-bottom:20px}}
.kpis{{display:flex;flex-wrap:wrap;gap:12px;margin-bottom:20px}}.kpi{{background:#fff;border:1px solid #dde3ea;padding:14px 20px;min-width:150px}}
.kpi b{{display:block;font-size:26px}}.kpi span{{font-size:13px;color:#5b6b7a}}
.grid{{display:grid;grid-template-columns:repeat(auto-fit,minmax(460px,1fr));gap:16px}}
.card{{background:#fff;border:1px solid #dde3ea;padding:8px}}.err{{color:#b42318;padding:12px}}</style></head><body>
<h1>{escape(req.title)}</h1><div class="meta">Dataset: {escape(d['name'])} - {len(df):,} rows - generated {datetime.now():%Y-%m-%d %H:%M}</div>
{('<div class="meta">Filters applied:<ul>' + fl + '</ul></div>') if fl else ''}
<div class="kpis">{''.join(f'<div class="kpi"><b>{escape(v)}</b><span>{escape(l)}</span></div>' for l, v in kpis)}</div>
<div class="grid">{''.join(f'<div class="card">{f}</div>' for f in figs)}</div>
<script>{get_plotlyjs()}</script></body></html>"""
    # Plotly must load before the chart scripts run; move the bundle into <head>.
    html = html.replace(f"<script>{get_plotlyjs()}</script></body>", "</body>")
    html = html.replace("</head>", f"<script>{get_plotlyjs()}</script></head>", 1)
    name = re.sub(r"[^\w.-]+", "_", req.title)
    return HTMLResponse(html, headers={"Content-Disposition": f'attachment; filename="{name}.html"'})
