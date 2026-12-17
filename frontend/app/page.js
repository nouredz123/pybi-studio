"use client";
import { useCallback, useEffect, useState } from "react";
import LoadTab from "../components/LoadTab";
import InspectTab from "../components/InspectTab";
import PrepareTab from "../components/PrepareTab";
import ExploreTab from "../components/ExploreTab";
import DashboardTab from "../components/DashboardTab";
import MLTab from "../components/MLTab";

const TABS = [["load", "Load data"], ["inspect", "Inspect"], ["prepare", "Prepare"], ["explore", "Explore"], ["dashboard", "Dashboard"], ["ml", "Predict"]];

export default function Home() {
  const [tab, setTab] = useState("load");
  const [meta, setMeta] = useState(null);
  const [note, setNote] = useState(null);
  const [busy, setBusy] = useState(false);
  const [log, setLog] = useState([]);
  const [dash, setDash] = useState({ items: [], filters: [] });
  const [loadedKey, setLoadedKey] = useState(null);
  const rev = meta ? `${meta.id}:${meta.rows}:${meta.cols}:${meta.columns.map((c) => c.name).join("|")}:${meta.can_undo}` : "";

  // Dashboards persist per dataset name in this browser.
  const key = meta ? `pybi:dash:${meta.name}` : null;
  useEffect(() => {
    if (!key || key === loadedKey) return;
    try { setDash(JSON.parse(localStorage.getItem(key)) || { items: [], filters: [] }); } catch { setDash({ items: [], filters: [] }); }
    setLoadedKey(key);
  }, [key, loadedKey]);
  useEffect(() => {
    if (key && key === loadedKey) try { localStorage.setItem(key, JSON.stringify(dash)); } catch {}
  }, [dash, key, loadedKey]);

  const run = useCallback(async (fn, ok) => {
    setBusy(true); setNote(null);
    try { await fn(); if (ok) setNote({ text: ok }); } catch (e) { setNote({ text: e.message, err: true }); }
    setBusy(false);
  }, []);

  const onLoaded = (m) => { setMeta(m); setLog([]); setLoadedKey(null); setTab("inspect"); };
  const addItem = (item) => {
    setDash((d) => ({ ...d, items: [...d.items, { ...item, id: Math.random().toString(36).slice(2, 9) }] }));
    setNote({ text: "Pinned to the dashboard." });
  };

  return (
    <div className="app">
      <nav className="rail" aria-label="Workflow">
        <div className="brand">PyBI <span>Studio</span></div>
        <div className="dsname">{meta ? meta.name : "No data loaded"}</div>
        {TABS.map(([id, label]) => (
          <button key={id} className={tab === id ? "on" : ""} disabled={id !== "load" && !meta} aria-current={tab === id ? "page" : undefined} onClick={() => { setTab(id); setNote(null); }}>{label}</button>
        ))}
        <div className="foot">{busy ? "Working..." : "Runs locally"}</div>
      </nav>
      <main className="main">
        {note && <div className={"msg" + (note.err ? " err" : "")} role="status">{note.text}</div>}
        {tab === "load" && <LoadTab meta={meta} onLoaded={onLoaded} run={run} />}
        {meta && tab === "inspect" && <InspectTab meta={meta} rev={rev} />}
        {meta && tab === "prepare" && <PrepareTab meta={meta} setMeta={setMeta} run={run} log={log} setLog={setLog} />}
        {meta && tab === "explore" && <ExploreTab key={meta.id} meta={meta} rev={rev} addItem={addItem} />}
        {meta && tab === "dashboard" && <DashboardTab meta={meta} rev={rev} dash={dash} setDash={setDash} run={run} goExplore={() => setTab("explore")} />}
        {meta && tab === "ml" && <MLTab key={meta.id + rev} meta={meta} run={run} />}
      </main>
    </div>
  );
}
