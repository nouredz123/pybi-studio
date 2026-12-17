"use client";
import { useEffect, useRef, useState } from "react";
import { getJSON } from "../lib/api";

export function Figure({ fig }) {
  const ref = useRef(null);
  useEffect(() => {
    let alive = true;
    const el = ref.current;
    import("plotly.js-dist-min").then((m) => {
      const Plotly = m.default || m;
      if (alive && el) Plotly.react(el, fig.data, fig.layout, { responsive: true, displaylogo: false });
    });
    return () => {
      alive = false;
      import("plotly.js-dist-min").then((m) => (m.default || m).purge(el));
    };
  }, [fig]);
  return <div ref={ref} className="plot" />;
}

/** Fetches a chart from the backend for a spec and renders it. */
export default function Plot({ dsId, spec, rev }) {
  const [fig, setFig] = useState(null);
  const [err, setErr] = useState("");
  const key = JSON.stringify(spec);
  useEffect(() => {
    let alive = true;
    const t = setTimeout(() => {
      getJSON(`/api/datasets/${dsId}/chart`, { method: "POST", body: { spec: JSON.parse(key) } })
        .then((f) => alive && (setFig(f), setErr("")))
        .catch((e) => alive && (setFig(null), setErr(e.message)));
    }, 250);
    return () => { alive = false; clearTimeout(t); };
  }, [dsId, key, rev]);
  if (err) return <div className="perr">{err}</div>;
  return fig ? <Figure fig={fig} /> : <div className="perr" style={{ color: "var(--muted)" }}>Drawing chart...</div>;
}

export function Kpi({ dsId, spec, rev, onRemove }) {
  const [val, setVal] = useState(null);
  const [err, setErr] = useState("");
  const key = JSON.stringify(spec);
  useEffect(() => {
    let alive = true;
    getJSON(`/api/datasets/${dsId}/kpi`, { method: "POST", body: { spec: JSON.parse(key) } })
      .then((r) => alive && (setVal(r.value), setErr("")))
      .catch((e) => alive && setErr(e.message));
    return () => { alive = false; };
  }, [dsId, key, rev]);
  const fmt = (v) => v == null ? "-" : typeof v === "string" ? v : Math.abs(v) >= 1000 ? v.toLocaleString(undefined, { maximumFractionDigits: 0 }) : +v.toFixed(2);
  return (
    <div className="kpi">
      {onRemove && <div className="tools"><button className="btn ghost sm" onClick={onRemove} aria-label="Remove indicator">Remove</button></div>}
      <b>{err ? "!" : fmt(val)}</b>
      <span>{err || spec.label || `${spec.agg} of ${spec.column || "rows"}`}</span>
    </div>
  );
}
