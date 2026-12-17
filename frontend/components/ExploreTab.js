"use client";
import { useState } from "react";
import Plot, { Kpi } from "./Plot";
import { Select, Text, FilterEditor, colsOf, cleanFilters } from "./ui";

const TYPES = [["bar", "Bar"], ["line", "Line"], ["area", "Area"], ["scatter", "Scatter"], ["histogram", "Histogram"], ["box", "Box plot"], ["pie", "Pie / donut"], ["heatmap", "Heatmap"], ["correlation", "Correlation matrix"]];
const AGGS = [["sum", "Sum"], ["mean", "Average"], ["median", "Median"], ["min", "Minimum"], ["max", "Maximum"], ["count", "Count of rows"], ["nunique", "Distinct count"]];

export default function ExploreTab({ meta, rev, addItem }) {
  const all = colsOf(meta), nums = colsOf(meta, "numeric"), dates = colsOf(meta, "datetime");
  const [s, setS] = useState({ type: "bar", agg: "sum" });
  const [filters, setFilters] = useState([]);
  const [kpi, setKpi] = useState({ agg: "sum" });
  const set = (k) => (v) => setS((o) => ({ ...o, [k]: v }));
  const t = s.type;
  const spec = { ...s, filters: cleanFilters(filters) };
  const xIsDate = dates.includes(s.x);
  const grouped = ["bar", "line", "area", "pie"].includes(t);

  return (
    <>
      <div className="page-head"><div><h2>Explore</h2><p>Pick a chart type and the columns to show. The chart updates as you go. Pin the ones you like to the dashboard.</p></div></div>
      <div className="cols2">
        <div>
          <div className="panel">
            <h3>Chart</h3>
            <Select label="Type" value={t} onChange={(v) => setS({ type: v, agg: v === "heatmap" ? "count" : "sum" })} options={TYPES} />
            {t !== "correlation" && (<>
              <Select label={t === "histogram" || t === "pie" ? "Column" : "X axis"} value={s.x} onChange={set("x")} options={t === "scatter" ? [...nums, ...dates] : all} placeholder="Choose..." />
              {!["histogram", "pie"].includes(t) && <Select label={t === "heatmap" ? "Y axis (category)" : "Y axis"} value={s.y} onChange={set("y")} options={t === "heatmap" ? all : t === "box" || t === "scatter" ? nums : nums} placeholder={grouped ? "None (count rows)" : "Choose..."} />}
              {t === "pie" && <Select label="Size by" value={s.y} onChange={set("y")} options={nums} placeholder="Count of rows" />}
              {t === "heatmap" && <Select label="Value" value={s.z} onChange={set("z")} options={nums} placeholder="Count of rows" />}
              {["bar", "line", "area", "scatter", "histogram", "box"].includes(t) && <Select label="Split by colour" value={s.color} onChange={set("color")} options={all.filter((c) => c !== s.x)} placeholder="No split" />}
              {(grouped || (t === "heatmap" && s.z)) && s.y && (
                <Select label="Combine values with" value={s.agg} onChange={set("agg")} options={t === "line" || t === "area" ? [...AGGS, ["none", "Don't combine"]] : AGGS} />
              )}
              {xIsDate && ["line", "area", "bar", "heatmap"].includes(t) && <Select label="Group dates by" value={s.time_grain} onChange={set("time_grain")} options={["day", "week", "month", "quarter", "year"]} placeholder="Exact date" />}
              {t === "bar" && <Select label="Sort bars" value={s.sort} onChange={set("sort")} options={[["value_desc", "Largest first"], ["value_asc", "Smallest first"]]} placeholder="Keep order" />}
              {(t === "bar" || t === "pie") && <Text label="Show only top N groups" type="number" value={s.top_n} onChange={(v) => set("top_n")(v ? +v : undefined)} />}
              {t === "bar" && s.color && <Select label="Bars" value={s.barmode || "group"} onChange={set("barmode")} options={[["group", "Side by side"], ["stack", "Stacked"]]} />}
              {t === "histogram" && <Text label="Number of bins" type="number" value={s.bins} onChange={(v) => set("bins")(v ? +v : undefined)} />}
              {t === "scatter" && <>
                <Select label="Bubble size" value={s.size} onChange={set("size")} options={nums} placeholder="Fixed" />
                <label className="check field"><input type="checkbox" checked={!!s.trendline} onChange={(e) => set("trendline")(e.target.checked)} /> Show trend line</label>
              </>}
            </>)}
            <Text label="Title (optional)" value={s.title} onChange={set("title")} />
          </div>
          <div className="panel">
            <h3>Filters</h3>
            <FilterEditor meta={meta} filters={filters} onChange={setFilters} />
          </div>
        </div>
        <div>
          <div className="panel">
            <div className="row" style={{ marginBottom: 6 }}>
              <h3 className="grow">Preview</h3>
              <button className="btn" onClick={() => addItem({ kind: "chart", spec, wide: false })}>Pin to dashboard</button>
            </div>
            <Plot dsId={meta.id} spec={spec} rev={rev} />
          </div>
          <div className="panel">
            <h3>Summary indicator</h3>
            <div className="row" style={{ alignItems: "flex-end" }}>
              <div style={{ width: 170 }}><Select label="Measure" value={kpi.agg} onChange={(v) => setKpi({ ...kpi, agg: v })} options={[...AGGS, ["missing", "Missing values"], ["rows", "Number of rows"]]} /></div>
              <div style={{ width: 190 }}><Select label="Column" value={kpi.column} onChange={(v) => setKpi({ ...kpi, column: v })} options={all} placeholder="(all rows)" /></div>
              <div style={{ width: 190 }}><Text label="Label" value={kpi.label} onChange={(v) => setKpi({ ...kpi, label: v })} placeholder="e.g. Total revenue" /></div>
            </div>
            <div className="row">
              <Kpi dsId={meta.id} rev={rev} spec={{ ...kpi, filters: cleanFilters(filters) }} />
              <button className="btn" onClick={() => addItem({ kind: "kpi", spec: { ...kpi, filters: cleanFilters(filters) } })}>Pin to dashboard</button>
            </div>
          </div>
        </div>
      </div>
    </>
  );
}
