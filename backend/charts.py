"""Filters, KPIs and Plotly figure construction from a declarative chart spec."""
import json
import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from pandas.api import types as pt

PALETTE = ["#2f4bff", "#14b8a6", "#f59e0b", "#e5484d", "#8b5cf6", "#64748b", "#22c55e", "#ec4899"]
px.defaults.color_discrete_sequence = PALETTE
AGGS = {"sum", "mean", "median", "min", "max", "count", "nunique"}


class SpecError(ValueError):
    pass


def apply_filters(df: pd.DataFrame, filters) -> pd.DataFrame:
    for f in filters or []:
        c, op, v = f.get("column"), f.get("op"), f.get("value")
        if c not in df.columns:
            raise SpecError(f"Filter column '{c}' not found.")
        s = df[c]
        if op == "notnull":
            df = df[s.notna()]
            continue
        if v is None or v == "" or v == []:
            continue
        if pt.is_datetime64_any_dtype(s):
            conv = lambda x: pd.to_datetime(x)
        elif pt.is_numeric_dtype(s):
            conv = lambda x: float(x)
        else:
            conv = lambda x: str(x)
        try:
            if op == "in":
                vals = [conv(x) for x in v]
                m = s.isin(vals) if not pt.is_string_dtype(s) else s.astype(str).isin(vals)
            elif op == "between":
                m = (s >= conv(v[0])) & (s <= conv(v[1]))
            elif op == "contains":
                m = s.astype(str).str.contains(str(v), case=False, regex=False)
            else:
                x = conv(v)
                m = {"eq": s == x, "ne": s != x, "gt": s > x, "gte": s >= x, "lt": s < x, "lte": s <= x}[op]
        except (KeyError, ValueError, TypeError, IndexError) as e:
            raise SpecError(f"Invalid filter on '{c}': {e}")
        df = df[m.fillna(False)]
    return df


def kpi_value(df: pd.DataFrame, spec: dict) -> dict:
    df = apply_filters(df, spec.get("filters"))
    c, agg = spec.get("column"), spec.get("agg", "count")
    if agg == "rows" or not c:
        v = len(df)
    else:
        if c not in df.columns:
            raise SpecError(f"Column '{c}' not found.")
        s = df[c]
        if agg == "missing":
            v = int(s.isna().sum())
        elif agg in ("count", "nunique"):
            v = int(s.count() if agg == "count" else s.nunique())
        elif agg in AGGS:
            if not pt.is_numeric_dtype(s) and agg not in ("min", "max"):
                raise SpecError(f"'{agg}' needs a numeric column.")
            v = getattr(s, agg)()
        else:
            raise SpecError("Unknown aggregation.")
    if isinstance(v, (pd.Timestamp,)):
        v = str(v.date())
    elif v is not None and not isinstance(v, str):
        v = None if pd.isna(v) else float(v)
    return {"value": v}


def _layout(fig, title=None):
    fig.update_layout(template="plotly_white", title=dict(text=title or "", x=0, font=dict(size=15)),
                      margin=dict(l=50, r=20, t=50 if title else 20, b=45), colorway=PALETTE,
                      font=dict(family="Segoe UI, Helvetica, Arial, sans-serif", size=12),
                      legend=dict(orientation="h", y=-0.22), height=380,
                      paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)")
    return fig


def _need(df, *cols):
    for c in cols:
        if c and c not in df.columns:
            raise SpecError(f"Column '{c}' not found.")


def _grain(df, x, grain):
    if grain and pt.is_datetime64_any_dtype(df[x]):
        rule = {"day": "D", "week": "W", "month": "M", "quarter": "Q", "year": "Y"}.get(grain)
        if rule:
            df = df.copy()
            df[x] = df[x].dt.to_period(rule).dt.start_time
    return df


def _aggregate(df, x, y, color, agg):
    keys = [k for k in (x, color) if k]
    if agg == "count" or not y:
        g = df.groupby(keys, dropna=True, observed=True).size().reset_index(name="value")
        return g, "Count of rows"
    if not pt.is_numeric_dtype(df[y]) and agg not in ("count", "nunique", "min", "max"):
        raise SpecError(f"'{agg}' needs a numeric Y column; '{y}' is not numeric.")
    g = df.groupby(keys, dropna=True, observed=True)[y].agg(agg).reset_index(name="value")
    return g, f"{agg.capitalize()} of {y}"


def build_figure(df: pd.DataFrame, spec: dict) -> dict:
    t = spec.get("type", "bar")
    x, y, color = spec.get("x") or None, spec.get("y") or None, spec.get("color") or None
    agg = spec.get("agg") or ("count" if not y else "sum")
    if agg not in AGGS and agg != "none":
        raise SpecError("Unknown aggregation.")
    df = apply_filters(df, spec.get("filters"))
    if df.empty:
        raise SpecError("No rows match the current filters.")
    _need(df, x, y, color)
    title = spec.get("title")
    top_n, sort = int(spec.get("top_n") or 0), spec.get("sort") or "none"

    if t in ("bar", "line", "area"):
        if not x:
            raise SpecError("Choose a column for the X axis.")
        df = _grain(df, x, spec.get("time_grain"))
        if agg == "none":
            if not y:
                raise SpecError("Choose a Y column or an aggregation.")
            d, ylab = df.sort_values(x), y
            d = d.rename(columns={y: "value"}) if y != color else d
            col = "value"
        else:
            d, ylab = _aggregate(df, x, y, color, agg)
            col = "value"
        if sort != "none" and t == "bar":
            order = d.groupby(x)[col].sum().sort_values(ascending=(sort == "value_asc"))
            d = d.set_index(x).loc[order.index].reset_index()
        elif t != "bar" or pt.is_numeric_dtype(d[x]) or pt.is_datetime64_any_dtype(d[x]):
            d = d.sort_values(x)
        if top_n and not pt.is_datetime64_any_dtype(d[x]):
            keep = d.groupby(x)[col].sum().sort_values(ascending=False).head(top_n).index
            d = d[d[x].isin(keep)]
        if t == "bar" and not pt.is_numeric_dtype(d[x]):
            d[x] = d[x].astype(str)
        fn = {"bar": px.bar, "line": px.line, "area": px.area}[t]
        kw = dict(markers=True) if t == "line" else {}
        if t == "bar" and color:
            kw["barmode"] = spec.get("barmode", "group")
        fig = fn(d, x=x, y=col, color=color, **kw)
        fig.update_yaxes(title=ylab if agg == "none" else ylab)
        fig.update_xaxes(title=x)
        if t == "bar" and sort != "none":
            fig.update_xaxes(categoryorder="array", categoryarray=list(dict.fromkeys(d[x])))

    elif t == "scatter":
        if not (x and y):
            raise SpecError("Scatter plots need both X and Y columns.")
        for c in (x, y):
            if not pt.is_numeric_dtype(df[c]) and not pt.is_datetime64_any_dtype(df[c]):
                raise SpecError(f"'{c}' must be numeric for a scatter plot.")
        d = df.dropna(subset=[x, y])
        if len(d) > 5000:
            d = d.sample(5000, random_state=0)
        size = spec.get("size") or None
        _need(d, size)
        if size:
            d = d.dropna(subset=[size])
            d = d[d[size] >= 0] if pt.is_numeric_dtype(d[size]) else d
        fig = px.scatter(d, x=x, y=y, color=color, size=size, opacity=.7)
        if spec.get("trendline") and pt.is_numeric_dtype(d[x]) and len(d) > 2:
            m, b = np.polyfit(d[x].astype(float), d[y].astype(float), 1)
            r = np.corrcoef(d[x].astype(float), d[y].astype(float))[0, 1]
            xs = np.array([d[x].min(), d[x].max()], dtype=float)
            fig.add_trace(go.Scatter(x=xs, y=m * xs + b, mode="lines", name=f"Trend (r = {r:.2f})",
                                     line=dict(color="#111827", dash="dash")))

    elif t == "histogram":
        if not x:
            raise SpecError("Choose a column for the histogram.")
        fig = px.histogram(df, x=x, color=color, nbins=int(spec.get("bins") or 30), barmode="overlay",
                           opacity=.75 if color else 1)
        fig.update_yaxes(title="Count")

    elif t == "box":
        if not y or not pt.is_numeric_dtype(df[y]):
            raise SpecError("Box plots need a numeric Y column.")
        fig = px.box(df, x=x, y=y, color=color, points="outliers")

    elif t == "pie":
        if not x:
            raise SpecError("Choose a category column.")
        d, _ = _aggregate(df, x, y, None, agg if agg != "none" else "sum")
        d = d.sort_values("value", ascending=False)
        n = top_n or 8
        if len(d) > n:
            other = d.iloc[n:]["value"].sum()
            d = pd.concat([d.head(n), pd.DataFrame({x: ["Other"], "value": [other]})])
        d[x] = d[x].astype(str)
        fig = px.pie(d, names=x, values="value", hole=.45)
        fig.update_traces(textinfo="percent+label")

    elif t == "heatmap":
        if not (x and y):
            raise SpecError("Heatmaps need X and Y category columns.")
        if x == y:
            raise SpecError("Pick two different columns for a heatmap.")
        z = spec.get("z") or None
        _need(df, z)
        df = _grain(df, x, spec.get("time_grain"))
        if z and agg != "count":
            d = df.groupby([y, x], observed=True)[z].agg(agg if agg != "none" else "mean").reset_index(name="value")
        else:
            d = df.groupby([y, x], observed=True).size().reset_index(name="value")
        piv = d.pivot(index=y, columns=x, values="value")
        fig = px.imshow(piv, aspect="auto", color_continuous_scale="Blues", text_auto=".3g" if piv.size <= 120 else False)
        fig.update_xaxes(title=x)
        fig.update_yaxes(title=y)

    elif t == "correlation":
        num = df.select_dtypes("number")
        if num.shape[1] < 2:
            raise SpecError("Need at least two numeric columns.")
        fig = px.imshow(num.corr(), zmin=-1, zmax=1, color_continuous_scale="RdBu_r", text_auto=".2f", aspect="auto")

    else:
        raise SpecError(f"Unknown chart type '{t}'.")

    _layout(fig, title)
    return json.loads(fig.to_json())
