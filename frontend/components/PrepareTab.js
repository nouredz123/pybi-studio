"use client";
import { useState } from "react";
import { getJSON, api, saveBlob } from "../lib/api";
import { Select, Text, Chips, FilterEditor, colsOf, cleanFilters } from "./ui";

const OPS = [
  ["fill_missing", "Fill missing values"], ["drop_missing_rows", "Remove rows with missing values"],
  ["drop_duplicates", "Remove duplicate rows"], ["remove_outliers", "Remove outliers"], ["clip_outliers", "Cap outliers"],
  ["convert_type", "Change column type"], ["derive", "Create a calculated column"], ["rename", "Rename a column"],
  ["drop_columns", "Delete columns"], ["filter_rows", "Keep only rows matching a filter"],
];

export default function PrepareTab({ meta, setMeta, run, log, setLog }) {
  const [op, setOp] = useState("fill_missing");
  const [p, setP] = useState({});
  const all = colsOf(meta), nums = colsOf(meta, "numeric");
  const set = (k) => (v) => setP({ ...p, [k]: v });
  const choose = (v) => { setOp(v); setP({}); };

  const apply = () => run(async () => {
    const params = { ...p };
    if (op === "filter_rows") params.filters = cleanFilters(p.filters);
    const r = await getJSON(`/api/datasets/${meta.id}/clean`, { method: "POST", body: { op, params } });
    setMeta(r.meta);
    setLog((l) => [r.message, ...l]);
  });
  const act = (path, name) => run(async () => {
    const r = await getJSON(`/api/datasets/${meta.id}/${path}`, { method: "POST" });
    setMeta(r.meta);
    setLog((l) => [r.message, ...l]);
  });
  const download = (fmt) => run(async () => {
    const res = await api(`/api/datasets/${meta.id}/download?fmt=${fmt}`);
    saveBlob(await res.blob(), `${meta.name}_prepared.${fmt}`);
  });

  return (
    <>
      <div className="page-head">
        <div><h2>Prepare</h2><p>Each step changes your working copy only. Undo any step, or restore the original file.</p></div>
        <div className="row">
          <button className="btn ghost" disabled={!meta.can_undo} onClick={() => act("undo")}>Undo</button>
          <button className="btn ghost" onClick={() => act("reset")}>Restore original</button>
          <button className="btn ghost" onClick={() => download("csv")}>Download CSV</button>
          <button className="btn ghost" onClick={() => download("xlsx")}>Download Excel</button>
        </div>
      </div>
      <div className="cols2">
        <div className="panel">
          <Select label="What do you want to do?" value={op} onChange={choose} options={OPS} />
          {op === "fill_missing" && (<>
            <Select label="Column" value={p.column} onChange={set("column")} options={all} placeholder="Choose..." />
            <Select label="Fill with" value={p.strategy || "median"} onChange={set("strategy")} options={[["median", "Median (numbers)"], ["mean", "Mean (numbers)"], ["mode", "Most common value"], ["zero", "Zero"], ["constant", "A value I type"], ["ffill", "Previous row's value"], ["bfill", "Next row's value"]]} />
            {p.strategy === "constant" && <Text label="Value" value={p.value} onChange={set("value")} />}
          </>)}
          {op === "drop_missing_rows" && <Chips label="Only look at these columns (none selected = all)" options={all} value={p.columns || []} onChange={set("columns")} />}
          {op === "drop_duplicates" && <p className="hint" style={{ marginBottom: 11 }}>Removes rows that are identical in every column.</p>}
          {(op === "remove_outliers" || op === "clip_outliers") && (<>
            <Select label="Numeric column" value={p.column} onChange={set("column")} options={nums} placeholder="Choose..." />
            <Text label="Strictness (IQR multiplier)" type="number" value={p.factor ?? 1.5} onChange={(v) => set("factor")(v)} hint="1.5 is standard. Higher values flag fewer outliers." />
          </>)}
          {op === "convert_type" && (<>
            <Select label="Column" value={p.column} onChange={set("column")} options={all} placeholder="Choose..." />
            <Select label="Convert to" value={p.to} onChange={set("to")} options={[["numeric", "Number"], ["datetime", "Date"], ["category", "Category"], ["string", "Text"]]} placeholder="Choose..." />
          </>)}
          {op === "derive" && (<>
            <Text label="New column name" value={p.name} onChange={set("name")} />
            <Text label="Formula" value={p.expression} onChange={set("expression")} placeholder="revenue / units" hint="Use column names with + - * / and parentheses. Wrap names that contain spaces in backticks." />
          </>)}
          {op === "rename" && (<>
            <Select label="Column" value={p.column} onChange={set("column")} options={all} placeholder="Choose..." />
            <Text label="New name" value={p.new_name} onChange={set("new_name")} />
          </>)}
          {op === "drop_columns" && <Chips label="Columns to delete" options={all} value={p.columns || []} onChange={set("columns")} />}
          {op === "filter_rows" && <FilterEditor meta={meta} filters={p.filters || []} onChange={set("filters")} />}
          <button className="btn" onClick={apply}>Apply step</button>
        </div>
        <div className="panel">
          <h3>Steps in this session</h3>
          {log.length ? <ol className="tips" reversed>{log.map((m, i) => <li key={i}>{m}</li>)}</ol> : <p className="hint">No steps yet. Your first step will appear here.</p>}
          <p className="hint" style={{ marginTop: 12 }}>Current data: {meta.rows.toLocaleString()} rows, {meta.cols} columns.</p>
        </div>
      </div>
    </>
  );
}
