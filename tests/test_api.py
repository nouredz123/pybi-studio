"""End-to-end checks on three different datasets plus a user-style upload.
Run from the project root:  pytest -s tests"""
import io
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))
import pandas as pd
import pytest
from fastapi.testclient import TestClient
from main import app

c = TestClient(app)


def load(name):
    r = c.post(f"/api/samples/{name}")
    assert r.status_code == 200, r.text
    return r.json()


def test_unseen_csv_upload_and_full_flow():
    csv = "city,temp,date,pop\n" + "Oran,21.5,2024-01-01,800000\nAlger,19,2024-01-02,2500000\nOran,,2024-01-03,800000\n" * 30
    r = c.post("/api/upload", files={"file": ("cities.csv", csv, "text/csv")})
    assert r.status_code == 200
    m = r.json()
    kinds = {x["name"]: x["kind"] for x in m["columns"]}
    assert kinds["temp"] == "numeric" and kinds["date"] == "datetime"
    assert c.post(f"/api/datasets/{m['id']}/chart", json={"spec": {"type": "bar", "x": "city", "y": "pop", "agg": "mean"}}).status_code == 200


def test_bad_inputs_are_reported_not_crashing():
    m = load("Retail sales (business)")
    bad = c.post(f"/api/datasets/{m['id']}/chart", json={"spec": {"type": "scatter", "x": "region", "y": "revenue"}})
    assert bad.status_code == 400 and "numeric" in bad.json()["detail"]
    assert c.post("/api/upload", files={"file": ("x.pdf", b"nope")}).status_code == 400
    assert c.post(f"/api/datasets/{m['id']}/clean", json={"op": "fill_missing", "params": {"column": "region", "strategy": "mean"}}).status_code == 400


@pytest.mark.parametrize("name,target,task", [
    ("Retail sales (business)", "revenue", "regression"),
    ("Student performance (education)", "passed", "classification"),
    ("Machine failures (engineering)", "failure", "classification"),
])
def test_dataset_end_to_end(name, target, task):
    m = load(name)
    did = m["id"]
    q = c.get(f"/api/datasets/{did}/quality").json()
    print(f"\n=== {name}: {m['rows']} rows x {m['cols']} cols | quality {q['score']}/100 | "
          f"dups {q['duplicates']} | missing {q['missing_cells']} | outliers {q['outliers']}")
    # prepare
    for col in [x for x in q["columns"] if x["missing"]]:
        strat = "median" if col["kind"] == "numeric" else "mode"
        r = c.post(f"/api/datasets/{did}/clean", json={"op": "fill_missing", "params": {"column": col["name"], "strategy": strat}})
        assert r.status_code == 200
    r = c.post(f"/api/datasets/{did}/clean", json={"op": "drop_duplicates", "params": {}}).json()
    print("   ", r["message"])
    q2 = c.get(f"/api/datasets/{did}/quality").json()
    print(f"    after cleaning -> quality {q2['score']}/100, missing {q2['missing_cells']}, dups {q2['duplicates']}")
    assert q2["missing_cells"] == 0 and q2["duplicates"] == 0
    assert c.post(f"/api/datasets/{did}/undo").status_code == 200
    assert c.post(f"/api/datasets/{did}/reset").status_code == 200
    # charts: every type
    cols = {x["name"]: x["kind"] for x in m["columns"]}
    num = [k for k, v in cols.items() if v == "numeric"]
    cat = [k for k, v in cols.items() if v == "categorical"]
    low = [x["name"] for x in m["columns"] if x["unique"] <= 12]
    specs = [{"type": "bar", "x": cat[0], "y": num[0], "agg": "mean", "sort": "value_desc"},
             {"type": "line", "x": num[0], "y": num[1], "agg": "mean"},
             {"type": "scatter", "x": num[0], "y": num[1], "color": cat[0], "trendline": True},
             {"type": "histogram", "x": num[0], "bins": 20}, {"type": "box", "x": cat[0], "y": num[0]},
             {"type": "pie", "x": cat[0], "agg": "count"}, {"type": "heatmap", "x": low[0], "y": low[1]},
             {"type": "correlation"}]
    for s in specs:
        r = c.post(f"/api/datasets/{did}/chart", json={"spec": s})
        assert r.status_code == 200, (s, r.text)
        assert r.json()["data"]
    print(f"    {len(specs)} chart types rendered")
    flt = [{"column": cat[0], "op": "in", "value": [str(m['columns'][[x['name'] for x in m['columns']].index(cat[0])]['values'][0])]}]
    k = c.post(f"/api/datasets/{did}/kpi", json={"spec": {"column": num[0], "agg": "sum", "filters": flt}}).json()
    assert k["value"] is not None
    # ML
    feats = [x for x in cols if x != target]
    r = c.post(f"/api/datasets/{did}/ml/train", json={"target": target, "features": feats, "algorithm": "forest"})
    assert r.status_code == 200, r.text
    res = r.json()
    assert res["task"] == task
    print("    ML", res["task"], {k: round(v, 3) for k, v in res["metrics"].items()})
    for n in res["notes"]:
        print("     -", n)
    p = c.post("/api/ml/predict", json={"model_id": res["model_id"], "values": {s["name"]: s["default"] for s in res["schema"]}})
    assert p.status_code == 200, p.text
    print("    prediction for a typical row:", p.json()["prediction"])
    for algo in ("linear", "tree"):
        assert c.post(f"/api/datasets/{did}/ml/train", json={"target": target, "features": feats, "algorithm": algo}).status_code == 200
    # export
    items = [{"kind": "kpi", "spec": {"column": num[0], "agg": "mean", "label": "avg"}},
             {"kind": "chart", "spec": specs[0]}, {"kind": "chart", "spec": specs[3]}]
    ex = c.post(f"/api/datasets/{did}/export/html", json={"title": "T", "items": items, "filters": flt})
    assert ex.status_code == 200 and "plotly" in ex.text.lower() and ex.text.count("plotly-graph-div") == 2
    assert c.get(f"/api/datasets/{did}/download").status_code == 200
    assert c.get(f"/api/datasets/{did}/download?fmt=xlsx").status_code == 200
