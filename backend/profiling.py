"""Column typing and data-quality profiling."""
import warnings
import numpy as np
import pandas as pd
from pandas.api import types as pt


def kind_of(s: pd.Series) -> str:
    if pt.is_bool_dtype(s):
        return "boolean"
    if pt.is_datetime64_any_dtype(s):
        return "datetime"
    if pt.is_numeric_dtype(s):
        return "numeric"
    n = s.nunique(dropna=True)
    if isinstance(s.dtype, pd.CategoricalDtype) or n <= 50 or n <= 0.05 * max(len(s), 1):
        return "categorical"
    return "text"


def infer_types(df: pd.DataFrame) -> pd.DataFrame:
    """Convert string columns that are really dates or numbers."""
    df = df.copy()
    for c in df.columns:
        s = df[c]
        if pt.is_numeric_dtype(s) or pt.is_datetime64_any_dtype(s) or pt.is_bool_dtype(s):
            continue
        nn = s.dropna()
        if nn.empty:
            continue
        sample = nn.astype(str).head(300)
        num = pd.to_numeric(sample.str.replace(",", "", regex=False), errors="coerce")
        if num.notna().mean() > 0.95:
            df[c] = pd.to_numeric(s.astype(str).str.replace(",", "", regex=False), errors="coerce")
            continue
        if sample.str.contains(r"\d{1,4}[-/.]\d{1,2}[-/.]\d{1,4}", regex=True).mean() > 0.9:
            with warnings.catch_warnings():
                warnings.simplefilter("ignore")
                parsed = pd.to_datetime(sample, errors="coerce")
            if parsed.notna().mean() > 0.95:
                with warnings.catch_warnings():
                    warnings.simplefilter("ignore")
                    df[c] = pd.to_datetime(s, errors="coerce")
    return df


def iqr_bounds(s: pd.Series, factor: float = 1.5):
    q1, q3 = s.quantile(.25), s.quantile(.75)
    i = q3 - q1
    return q1 - factor * i, q3 + factor * i


def _num(v):
    if v is None or (isinstance(v, float) and not np.isfinite(v)):
        return None
    return float(v)


def column_info(df: pd.DataFrame) -> list:
    out = []
    for c in df.columns:
        s = df[c]
        k = kind_of(s)
        info = {"name": c, "dtype": str(s.dtype), "kind": k, "missing": int(s.isna().sum()),
                "unique": int(s.nunique(dropna=True))}
        if k == "numeric":
            nn = s.dropna()
            info.update(min=_num(nn.min()) if len(nn) else None, max=_num(nn.max()) if len(nn) else None)
        elif k == "datetime":
            nn = s.dropna()
            info.update(min=str(nn.min().date()) if len(nn) else None, max=str(nn.max().date()) if len(nn) else None)
        elif k in ("categorical", "boolean"):
            info["values"] = [str(v) for v in s.dropna().value_counts().head(100).index]
        out.append(info)
    return out


def quality_report(df: pd.DataFrame) -> dict:
    rows, cols = df.shape
    dup = int(df.duplicated().sum())
    miss = int(df.isna().sum().sum())
    columns, tips = [], []
    outlier_total = 0
    for c in df.columns:
        s = df[c]
        k = kind_of(s)
        m = int(s.isna().sum())
        item = {"name": c, "dtype": str(s.dtype), "kind": k, "missing": m,
                "missing_pct": round(100 * m / rows, 2) if rows else 0,
                "unique": int(s.nunique(dropna=True)), "outliers": 0}
        if k == "numeric" and s.notna().sum() > 3:
            lo, hi = iqr_bounds(s.dropna())
            o = int(((s < lo) | (s > hi)).sum())
            item.update(outliers=o, min=_num(s.min()), max=_num(s.max()), mean=_num(s.mean()),
                        median=_num(s.median()), std=_num(s.std()))
            outlier_total += o
            if o:
                tips.append(f"'{c}' has {o} possible outliers (outside the IQR range). Review them, then remove or clip them in Prepare.")
        elif k in ("categorical", "boolean", "text"):
            vc = s.value_counts().head(5)
            item["top"] = [{"value": str(i), "count": int(v)} for i, v in vc.items()]
        elif k == "datetime":
            nn = s.dropna()
            if len(nn):
                item.update(min=str(nn.min().date()), max=str(nn.max().date()))
        if item["missing_pct"] >= 30:
            tips.append(f"'{c}' is {item['missing_pct']}% empty. Consider dropping the column.")
        elif m:
            how = "median" if k == "numeric" else "most frequent value"
            tips.append(f"'{c}' has {m} missing values. Filling with the {how} is a common fix.")
        if item["unique"] <= 1 and rows > 1:
            tips.append(f"'{c}' has a single value, so it carries no information.")
        columns.append(item)
    if dup:
        tips.insert(0, f"{dup} duplicate rows found. Remove them in Prepare.")
    cells = max(rows * cols, 1)
    score = 100 - min(40, 100 * miss / cells * 2) - min(20, 100 * dup / max(rows, 1) * 2) \
        - min(20, 100 * outlier_total / cells * 4)
    return {"rows": rows, "cols": cols, "duplicates": dup, "missing_cells": miss,
            "missing_pct": round(100 * miss / cells, 2), "outliers": outlier_total,
            "score": int(round(max(score, 0))), "columns": columns, "tips": tips}
