"""Data preparation operations. Each returns (new_df, human readable message)."""
import numpy as np
import pandas as pd
from pandas.api import types as pt
from profiling import iqr_bounds


class OpError(ValueError):
    pass


def _col(df, name):
    if name not in df.columns:
        raise OpError(f"Column '{name}' does not exist.")
    return name


def apply_op(df: pd.DataFrame, op: str, p: dict):
    df = df.copy()
    if op == "drop_duplicates":
        n = len(df)
        df = df.drop_duplicates().reset_index(drop=True)
        return df, f"Removed {n - len(df)} duplicate rows."

    if op == "drop_missing_rows":
        cols = p.get("columns") or list(df.columns)
        n = len(df)
        df = df.dropna(subset=[_col(df, c) for c in cols]).reset_index(drop=True)
        return df, f"Removed {n - len(df)} rows with missing values."

    if op == "fill_missing":
        c = _col(df, p.get("column"))
        s, how = df[c], p.get("strategy", "median")
        n = int(s.isna().sum())
        if how in ("mean", "median") and not pt.is_numeric_dtype(s):
            raise OpError(f"'{how}' only works on numeric columns.")
        if how == "mean":
            val = s.mean()
        elif how == "median":
            val = s.median()
        elif how == "mode":
            m = s.mode(dropna=True)
            if m.empty:
                raise OpError("Column has no values to compute a mode.")
            val = m.iloc[0]
        elif how == "zero":
            val = 0
        elif how == "constant":
            val = p.get("value")
            if pt.is_numeric_dtype(s):
                val = pd.to_numeric(val, errors="coerce")
                if pd.isna(val):
                    raise OpError("Enter a number for a numeric column.")
            elif pt.is_datetime64_any_dtype(s):
                val = pd.to_datetime(val)
        elif how in ("ffill", "bfill"):
            df[c] = s.ffill() if how == "ffill" else s.bfill()
            return df, f"Filled {n} missing values in '{c}' ({how})."
        else:
            raise OpError("Unknown fill strategy.")
        df[c] = s.fillna(val)
        return df, f"Filled {n} missing values in '{c}' with {how} ({val})."

    if op == "drop_columns":
        cols = [_col(df, c) for c in p.get("columns", [])]
        if not cols:
            raise OpError("Choose at least one column.")
        return df.drop(columns=cols), f"Dropped {len(cols)} column(s)."

    if op == "rename":
        c = _col(df, p.get("column"))
        new = str(p.get("new_name", "")).strip()
        if not new or (new in df.columns and new != c):
            raise OpError("Pick a new, unused column name.")
        return df.rename(columns={c: new}), f"Renamed '{c}' to '{new}'."

    if op == "convert_type":
        c, to = _col(df, p.get("column")), p.get("to")
        s = df[c]
        if to == "numeric":
            conv = pd.to_numeric(s.astype(str).str.replace(",", "", regex=False), errors="coerce")
            conv[s.isna()] = np.nan
        elif to == "datetime":
            conv = pd.to_datetime(s, errors="coerce")
        elif to == "category":
            conv = s.astype("category")
        elif to == "string":
            conv = s.astype(str).where(s.notna(), None)
        else:
            raise OpError("Unknown target type.")
        lost = int(conv.isna().sum() - s.isna().sum())
        df[c] = conv
        return df, f"Converted '{c}' to {to}." + (f" {lost} values could not be converted and became empty." if lost > 0 else "")

    if op in ("remove_outliers", "clip_outliers"):
        c = _col(df, p.get("column"))
        if not pt.is_numeric_dtype(df[c]):
            raise OpError("Outlier handling needs a numeric column.")
        lo, hi = iqr_bounds(df[c].dropna(), float(p.get("factor", 1.5)))
        mask = (df[c] < lo) | (df[c] > hi)
        k = int(mask.sum())
        if op == "remove_outliers":
            return df[~mask].reset_index(drop=True), f"Removed {k} outlier rows from '{c}' (outside {lo:.3g} to {hi:.3g})."
        df[c] = df[c].clip(lo, hi)
        return df, f"Clipped {k} outliers in '{c}' to {lo:.3g} - {hi:.3g}."

    if op == "derive":
        name, expr = str(p.get("name", "")).strip(), str(p.get("expression", "")).strip()
        if not name or not expr:
            raise OpError("Give the new column a name and a formula, e.g. revenue / units.")
        try:
            df[name] = df.eval(expr)
        except Exception as e:
            raise OpError(f"Formula could not be evaluated: {e}")
        return df, f"Created column '{name}' = {expr}."

    if op == "filter_rows":
        from charts import apply_filters
        n = len(df)
        df = apply_filters(df, p.get("filters", [])).reset_index(drop=True)
        return df, f"Kept {len(df)} of {n} rows."

    raise OpError(f"Unknown operation '{op}'.")
