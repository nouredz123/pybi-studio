"use client";

export function Select({ label, value, onChange, options, placeholder, hint }) {
  return (
    <div className="field">
      <label>{label}</label>
      <select value={value ?? ""} onChange={(e) => onChange(e.target.value || undefined)}>
        {placeholder !== undefined && <option value="">{placeholder}</option>}
        {options.map((o) => {
          const [v, l] = Array.isArray(o) ? o : [o, o];
          return <option key={v} value={v}>{l}</option>;
        })}
      </select>
      {hint && <span className="hint">{hint}</span>}
    </div>
  );
}

export function Text({ label, value, onChange, type = "text", hint, placeholder }) {
  return (
    <div className="field">
      <label>{label}</label>
      <input type={type} value={value ?? ""} placeholder={placeholder} onChange={(e) => onChange(e.target.value)} />
      {hint && <span className="hint">{hint}</span>}
    </div>
  );
}

export function Chips({ label, options, value, onChange }) {
  const toggle = (o) => onChange(value.includes(o) ? value.filter((x) => x !== o) : [...value, o]);
  return (
    <div className="field">
      {label && <label>{label}</label>}
      <div className="chips">
        {options.map((o) => (
          <button type="button" key={o} className={"chip" + (value.includes(o) ? " on" : "")} aria-pressed={value.includes(o)} onClick={() => toggle(o)}>{o}</button>
        ))}
      </div>
    </div>
  );
}

export const colsOf = (meta, ...kinds) => (meta?.columns || []).filter((c) => !kinds.length || kinds.includes(c.kind)).map((c) => c.name);

/** Row of filters. Each filter: {column, op, value}. */
export function FilterEditor({ meta, filters, onChange }) {
  const set = (i, patch) => onChange(filters.map((f, j) => (j === i ? { ...f, ...patch } : f)));
  const add = () => {
    const c = meta.columns[0];
    onChange([...filters, defaultFilter(c)]);
  };
  return (
    <div>
      {filters.map((f, i) => {
        const col = meta.columns.find((c) => c.name === f.column) || meta.columns[0];
        return (
          <div className="filter" key={i}>
            <select aria-label="Filter column" value={f.column} onChange={(e) => onChange(filters.map((x, j) => (j === i ? defaultFilter(meta.columns.find((c) => c.name === e.target.value)) : x)))}>
              {meta.columns.map((c) => <option key={c.name}>{c.name}</option>)}
            </select>
            {col.kind === "numeric" && (
              <>
                <span className="hint">between</span>
                <input type="number" aria-label="Minimum" style={{ width: 90 }} value={f.value?.[0] ?? ""} onChange={(e) => set(i, { value: [e.target.value, f.value?.[1]] })} />
                <span className="hint">and</span>
                <input type="number" aria-label="Maximum" style={{ width: 90 }} value={f.value?.[1] ?? ""} onChange={(e) => set(i, { value: [f.value?.[0], e.target.value] })} />
              </>
            )}
            {col.kind === "datetime" && (
              <>
                <input type="date" aria-label="From" value={f.value?.[0] ?? ""} onChange={(e) => set(i, { value: [e.target.value, f.value?.[1]] })} />
                <span className="hint">to</span>
                <input type="date" aria-label="To" value={f.value?.[1] ?? ""} onChange={(e) => set(i, { value: [f.value?.[0], e.target.value] })} />
              </>
            )}
            {(col.kind === "categorical" || col.kind === "boolean") && (
              <div style={{ flex: 1 }}><Chips options={col.values || []} value={f.value || []} onChange={(v) => set(i, { value: v })} /></div>
            )}
            {col.kind === "text" && <input type="text" aria-label="Contains" placeholder="contains..." value={f.value ?? ""} onChange={(e) => set(i, { value: e.target.value })} />}
            <button className="btn ghost sm" onClick={() => onChange(filters.filter((_, j) => j !== i))}>Remove</button>
          </div>
        );
      })}
      <button className="btn ghost sm" onClick={add}>Add filter</button>
    </div>
  );
}

function defaultFilter(c) {
  if (c.kind === "numeric") return { column: c.name, op: "between", value: [c.min, c.max] };
  if (c.kind === "datetime") return { column: c.name, op: "between", value: [c.min, c.max] };
  if (c.kind === "text") return { column: c.name, op: "contains", value: "" };
  return { column: c.name, op: "in", value: [] };
}

export const cleanFilters = (fs) => (fs || []).filter((f) => f.op === "between" ? f.value?.[0] !== "" && f.value?.[1] !== "" && f.value?.[0] != null && f.value?.[1] != null : f.value !== "" && !(Array.isArray(f.value) && !f.value.length));
