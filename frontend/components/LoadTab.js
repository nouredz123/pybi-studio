"use client";
import { useEffect, useState } from "react";
import { getJSON } from "../lib/api";

export default function LoadTab({ onLoaded, meta, run }) {
  const [samples, setSamples] = useState([]);
  const [over, setOver] = useState(false);
  useEffect(() => { getJSON("/api/samples").then(setSamples).catch(() => {}); }, []);

  const upload = (file) => {
    if (!file) return;
    const form = new FormData();
    form.append("file", file);
    run(async () => onLoaded(await getJSON("/api/upload", { method: "POST", form })), `Loaded ${file.name}.`);
  };
  const sample = (name) => run(async () => onLoaded(await getJSON(`/api/samples/${encodeURIComponent(name)}`, { method: "POST" })), `Loaded ${name}.`);

  return (
    <>
      <div className="page-head"><div><h2>Load data</h2><p>Open your own file or start with a demo dataset. Nothing leaves your computer.</p></div></div>
      <div className="panel">
        <label className={"drop" + (over ? " over" : "")} onDragOver={(e) => { e.preventDefault(); setOver(true); }} onDragLeave={() => setOver(false)}
          onDrop={(e) => { e.preventDefault(); setOver(false); upload(e.dataTransfer.files[0]); }} style={{ display: "block" }}>
          <h3>Drop a file here, or click to choose one</h3>
          <p className="hint">CSV, TSV, Excel (.xlsx) or JSON</p>
          <input type="file" accept=".csv,.tsv,.txt,.xlsx,.xls,.json" hidden onChange={(e) => upload(e.target.files[0])} />
        </label>
      </div>
      <div className="panel">
        <h3>Demo datasets</h3>
        <div className="row">{samples.map((s) => <button key={s} className="btn ghost" onClick={() => sample(s)}>{s}</button>)}</div>
        <p className="hint" style={{ marginTop: 8 }}>Each demo includes missing values, duplicates or outliers so you can try the cleaning tools.</p>
      </div>
      {meta && <div className="msg">Working with <b>{meta.name}</b>: {meta.rows.toLocaleString()} rows, {meta.cols} columns. Continue with Inspect.</div>}
    </>
  );
}
