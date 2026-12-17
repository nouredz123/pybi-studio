"use client";
import { useEffect, useState } from "react";
import { getJSON } from "../lib/api";

const f = (v, d = 2) => v == null ? "-" : Math.abs(v) >= 1000 ? Math.round(v).toLocaleString() : +v.toFixed(d);

export default function InspectTab({ meta, rev }) {
  const [q, setQ] = useState(null);
  const [page, setPage] = useState(0);
  const [sort, setSort] = useState(null);
  const [desc, setDesc] = useState(false);
  const [data, setData] = useState(null);
  const size = 25;

  useEffect(() => { getJSON(`/api/datasets/${meta.id}/quality`).then(setQ); }, [meta.id, rev]);
  useEffect(() => { setPage(0); }, [meta.id, rev]);
  useEffect(() => {
    const qs = new URLSearchParams({ limit: size, offset: page * size, desc });
    if (sort) qs.set("sort", sort);
    getJSON(`/api/datasets/${meta.id}/preview?${qs}`).then(setData);
  }, [meta.id, rev, page, sort, desc]);

  if (!q) return <p>Profiling data...</p>;
  const tone = q.score >= 90 ? "ok" : q.score >= 70 ? "warn" : "bad";
  const toggleSort = (c) => { if (sort === c) setDesc(!desc); else { setSort(c); setDesc(false); } };

  return (
    <>
      <div className="page-head"><div><h2>Inspect</h2><p>Check how clean the data is before you analyse it. Fix problems in Prepare.</p></div></div>
      <div className="stats">
        <div className="stat"><b>{q.rows.toLocaleString()}</b><span>rows</span></div>
        <div className="stat"><b>{q.cols}</b><span>columns</span></div>
        <div className={"stat " + tone}><b>{q.score}/100</b><span>quality score</span></div>
        <div className={"stat " + (q.missing_cells ? "warn" : "ok")}><b>{q.missing_cells.toLocaleString()}</b><span>missing cells ({q.missing_pct}%)</span></div>
        <div className={"stat " + (q.duplicates ? "warn" : "ok")}><b>{q.duplicates}</b><span>duplicate rows</span></div>
        <div className={"stat " + (q.outliers ? "warn" : "ok")}><b>{q.outliers}</b><span>possible outliers</span></div>
      </div>

      <div className="panel">
        <h3>{q.tips.length ? "Suggestions" : "No problems found"}</h3>
        {q.tips.length ? <ul className="tips">{q.tips.map((t, i) => <li key={i}>{t}</li>)}</ul> : <p className="hint">The data looks ready for analysis.</p>}
      </div>

      <div className="panel">
        <h3>Columns</h3>
        <div className="tablewrap">
          <table>
            <thead><tr><th>Column</th><th>Type</th><th>Missing</th><th>Unique</th><th>Min</th><th>Mean</th><th>Max</th><th>Outliers</th><th>Most common</th></tr></thead>
            <tbody>
              {q.columns.map((c) => (
                <tr key={c.name}>
                  <td><b>{c.name}</b></td>
                  <td><span className={"tag " + c.kind}>{c.kind}</span></td>
                  <td><span className="bar"><i style={{ width: Math.min(100, c.missing_pct) + "%" }} /></span>{c.missing} ({c.missing_pct}%)</td>
                  <td className="num">{c.unique}</td>
                  <td className="num">{c.kind === "datetime" ? c.min : f(c.min)}</td>
                  <td className="num">{f(c.mean)}</td>
                  <td className="num">{c.kind === "datetime" ? c.max : f(c.max)}</td>
                  <td className="num">{c.outliers || "-"}</td>
                  <td>{c.top ? c.top.slice(0, 3).map((t) => `${t.value} (${t.count})`).join(", ") : ""}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>

      <div className="panel">
        <div className="row" style={{ marginBottom: 10 }}>
          <h3 className="grow">Data preview</h3>
          <span className="hint">{data ? `${page * size + 1}-${Math.min((page + 1) * size, data.total)} of ${data.total.toLocaleString()}` : ""}</span>
          <button className="btn ghost sm" disabled={page === 0} onClick={() => setPage(page - 1)}>Previous</button>
          <button className="btn ghost sm" disabled={!data || (page + 1) * size >= data.total} onClick={() => setPage(page + 1)}>Next</button>
        </div>
        {data && (
          <div className="tablewrap">
            <table>
              <thead><tr>{data.columns.map((c) => <th key={c} className="sortable" onClick={() => toggleSort(c)}>{c}{sort === c ? (desc ? " \u25BE" : " \u25B4") : ""}</th>)}</tr></thead>
              <tbody>{data.rows.map((r, i) => <tr key={i}>{r.map((v, j) => <td key={j} className={typeof v === "number" ? "num" : ""}>{v == null ? <span className="hint">empty</span> : typeof v === "string" && /^\d{4}-\d\d-\d\dT/.test(v) ? v.slice(0, 10) : String(v)}</td>)}</tr>)}</tbody>
            </table>
          </div>
        )}
      </div>
    </>
  );
}
