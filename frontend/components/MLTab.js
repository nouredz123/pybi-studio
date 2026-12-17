"use client";
import { useState } from "react";
import { Figure } from "./Plot";
import { Select, Chips, colsOf } from "./ui";
import { getJSON } from "../lib/api";

const pct = (v) => (v * 100).toFixed(1) + "%";
const num = (v) => Math.abs(v) >= 100 ? Math.round(v).toLocaleString() : +v.toFixed(3);

export default function MLTab({ meta, run }) {
  const all = colsOf(meta);
  const [target, setTarget] = useState();
  const [features, setFeatures] = useState(null);
  const [algo, setAlgo] = useState("forest");
  const [task, setTask] = useState("auto");
  const [test, setTest] = useState(0.25);
  const [res, setRes] = useState(null);
  const [vals, setVals] = useState({});
  const [pred, setPred] = useState(null);

  const feats = (features ?? all).filter((c) => c !== target);
  const train = () => run(async () => {
    const r = await getJSON(`/api/datasets/${meta.id}/ml/train`, { method: "POST", body: { target, features: feats, algorithm: algo, task, test_size: test } });
    setRes(r); setPred(null);
    setVals(Object.fromEntries(r.schema.map((s) => [s.name, s.default])));
  }, "Model trained.");
  const predict = () => run(async () => setPred(await getJSON("/api/ml/predict", { method: "POST", body: { model_id: res.model_id, values: vals } })));

  const m = res?.metrics;
  const cards = !m ? [] : res.task === "classification"
    ? [["Accuracy", pct(m.accuracy), "ok"], ["Naive guess", pct(m.baseline_accuracy), ""], ["Precision", pct(m.precision), ""], ["Recall", pct(m.recall), ""], ["F1 score", pct(m.f1), ""], ["5-fold average", `${pct(m.cv_mean)} \u00B1 ${pct(m.cv_std)}`, ""]]
    : [["R\u00B2", num(m.r2), "ok"], ["Avg error (MAE)", num(m.mae), ""], ["Naive error", num(m.baseline_mae), ""], ["RMSE", num(m.rmse), ""], ["5-fold R\u00B2", `${num(m.cv_mean)} \u00B1 ${num(m.cv_std)}`, ""]];

  return (
    <>
      <div className="page-head"><div><h2>Predict</h2><p>Choose a column to predict. PyBI Studio trains a simple model on part of your data, tests it on the rest, and explains how well it does.</p></div></div>
      <div className="cols2">
        <div className="panel">
          <Select label="Column to predict" value={target} onChange={(v) => { setTarget(v); setRes(null); }} options={all} placeholder="Choose..." />
          <Chips label="Columns to learn from" options={all.filter((c) => c !== target)} value={feats} onChange={setFeatures} />
          <Select label="Method" value={algo} onChange={setAlgo} options={[["forest", "Random forest (usually most accurate)"], ["tree", "Decision tree (simple rules)"], ["linear", "Linear / logistic (easiest to explain)"]]} />
          <Select label="Problem type" value={task} onChange={setTask} options={[["auto", "Detect automatically"], ["classification", "Pick a category"], ["regression", "Predict a number"]]} />
          <Select label="Rows held back for testing" value={String(test)} onChange={(v) => setTest(+v)} options={[["0.2", "20%"], ["0.25", "25%"], ["0.3", "30%"], ["0.4", "40%"]]} />
          <button className="btn" disabled={!target || !feats.length} onClick={train}>Train model</button>
        </div>
        <div>
          {!res ? <div className="panel empty"><h2>No model yet</h2><p>Choose a column to predict, then train the model. Missing values are handled for you.</p></div> : (<>
            <div className="panel">
              <h3>Result: {res.task === "classification" ? "predicting a category" : "predicting a number"} ({res.target})</h3>
              <ul className="tips" style={{ margin: "8px 0 14px" }}>{res.notes.map((n, i) => <li key={i}>{n}</li>)}</ul>
              <div className="stats">{cards.map(([l, v, t]) => <div key={l} className={"stat " + t}><b style={{ fontSize: 18 }}>{v}</b><span>{l}</span></div>)}</div>
              <p className="hint">Trained on {res.n_train.toLocaleString()} rows, tested on {res.n_test.toLocaleString()} rows the model had not seen.</p>
            </div>
            <div className="panel"><Figure fig={res.plots.main} /></div>
            <div className="panel"><Figure fig={res.plots.importance} /></div>
            <div className="panel">
              <h3>Try it</h3>
              <p className="hint" style={{ marginBottom: 10 }}>Change the values and see what the model predicts.</p>
              <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fill, minmax(190px, 1fr))", gap: "0 14px" }}>
                {res.schema.map((s) => s.kind === "numeric"
                  ? <div className="field" key={s.name}><label>{s.name}</label><input type="number" value={vals[s.name] ?? ""} onChange={(e) => setVals({ ...vals, [s.name]: e.target.value === "" ? "" : +e.target.value })} /></div>
                  : <Select key={s.name} label={s.name} value={vals[s.name]} onChange={(v) => setVals({ ...vals, [s.name]: v })} options={s.values} />)}
              </div>
              <button className="btn" onClick={predict}>Predict</button>
              {pred && (
                <div style={{ marginTop: 14 }}>
                  <div className="pred">{typeof pred.prediction === "number" ? num(pred.prediction) : pred.prediction}</div>
                  {pred.probabilities && <div className="probs">{Object.entries(pred.probabilities).map(([k, v]) => <div key={k}><span style={{ width: 70 }}>{k}</span><span className="bar"><i style={{ width: v * 100 + "%" }} /></span>{pct(v)}</div>)}</div>}
                </div>
              )}
            </div>
            <div className="panel">
              <h3>Sample test predictions</h3>
              <div className="tablewrap"><table><thead><tr><th>Actual</th><th>Predicted</th></tr></thead><tbody>{res.sample_predictions.map((r, i) => <tr key={i}><td>{r.actual}</td><td>{r.predicted}</td></tr>)}</tbody></table></div>
            </div>
          </>)}
        </div>
      </div>
    </>
  );
}
