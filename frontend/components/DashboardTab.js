"use client";
import { useState } from "react";
import Plot, { Kpi } from "./Plot";
import { FilterEditor, cleanFilters } from "./ui";
import { api, saveBlob } from "../lib/api";

export default function DashboardTab({ meta, rev, dash, setDash, run, goExplore }) {
  const [title, setTitle] = useState("My dashboard");
  const items = dash.items, gf = cleanFilters(dash.filters);
  const withGlobal = (spec) => ({ ...spec, filters: [...(spec.filters || []), ...gf] });
  const upd = (id, patch) => setDash({ ...dash, items: items.map((i) => (i.id === id ? { ...i, ...patch } : i)) });
  const del = (id) => setDash({ ...dash, items: items.filter((i) => i.id !== id) });
  const move = (id, d) => {
    const i = items.findIndex((x) => x.id === id), j = i + d;
    if (j < 0 || j >= items.length) return;
    const n = [...items]; [n[i], n[j]] = [n[j], n[i]];
    setDash({ ...dash, items: n });
  };

  const exportHtml = () => run(async () => {
    const res = await api(`/api/datasets/${meta.id}/export/html`, { method: "POST", body: { title, filters: gf, items: items.map(({ kind, spec }) => ({ kind, spec })) } });
    saveBlob(await res.blob(), `${title.replace(/\W+/g, "_")}.html`);
  }, "Report downloaded. It opens in any browser, offline.");
  const saveLayout = () => saveBlob(new Blob([JSON.stringify({ title, ...dash }, null, 2)], { type: "application/json" }), `${title.replace(/\W+/g, "_")}.pybi.json`);
  const loadLayout = (file) => {
    if (!file) return;
    file.text().then((t) => { try { const d = JSON.parse(t); setTitle(d.title || title); setDash({ items: d.items || [], filters: d.filters || [] }); } catch { alert("That file is not a PyBI Studio dashboard."); } });
  };

  const kpis = items.filter((i) => i.kind === "kpi"), charts = items.filter((i) => i.kind === "chart");
  const tools = (i) => (
    <div className="tools no-print">
      {i.kind === "chart" && <button className="btn ghost sm" onClick={() => upd(i.id, { wide: !i.wide })}>{i.wide ? "Narrow" : "Wide"}</button>}
      <button className="btn ghost sm" onClick={() => move(i.id, -1)} aria-label="Move earlier">Up</button>
      <button className="btn ghost sm" onClick={() => move(i.id, 1)} aria-label="Move later">Down</button>
      <button className="btn danger sm" onClick={() => del(i.id)}>Remove</button>
    </div>
  );

  return (
    <>
      <div className="page-head">
        <div>
          <input aria-label="Dashboard title" value={title} onChange={(e) => setTitle(e.target.value)} style={{ font: "inherit", fontSize: 22, fontWeight: 700, border: 0, borderBottom: "1px dashed var(--line)", background: "transparent", width: "min(520px, 100%)" }} />
          <p>Filters here apply to every chart and indicator. Layouts are saved in this browser per dataset name.</p>
        </div>
        <div className="row no-print">
          <button className="btn" disabled={!items.length} onClick={exportHtml}>Export HTML report</button>
          <button className="btn ghost" onClick={() => window.print()}>Print / save as PDF</button>
          <button className="btn ghost" onClick={saveLayout}>Save layout</button>
          <label className="btn ghost">Open layout<input type="file" accept=".json" hidden onChange={(e) => loadLayout(e.target.files[0])} /></label>
        </div>
      </div>
      <details className="panel no-print" open={!!dash.filters.length}>
        <summary style={{ cursor: "pointer", fontWeight: 650 }}>Dashboard filters {gf.length ? `(${gf.length} active)` : ""}</summary>
        <div style={{ marginTop: 10 }}><FilterEditor meta={meta} filters={dash.filters} onChange={(f) => setDash({ ...dash, filters: f })} /></div>
      </details>
      {!items.length ? (
        <div className="panel empty"><h2>Your dashboard is empty</h2><p>Build a chart or indicator in Explore, then pin it here.</p><button className="btn" style={{ marginTop: 14 }} onClick={goExplore}>Go to Explore</button></div>
      ) : (<>
        {!!kpis.length && <div className="kpis">{kpis.map((i) => <div key={i.id} style={{ position: "relative" }}><Kpi dsId={meta.id} rev={rev} spec={withGlobal(i.spec)} />{tools(i)}</div>)}</div>}
        <div className="dash">
          {charts.map((i) => <div key={i.id} className={"card" + (i.wide ? " wide" : "")}>{tools(i)}<Plot dsId={meta.id} rev={rev} spec={withGlobal(i.spec)} /></div>)}
        </div>
      </>)}
    </>
  );
}
