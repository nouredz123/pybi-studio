"""Built-in demo datasets (generated deterministically) so the app can be tried
immediately and shown to work on business, education and engineering data."""
import numpy as np
import pandas as pd


def sales() -> pd.DataFrame:
    rng = np.random.default_rng(7)
    n = 1500
    dates = pd.to_datetime("2024-01-01") + pd.to_timedelta(rng.integers(0, 730, n), unit="D")
    region = rng.choice(["North", "South", "East", "West"], n, p=[.3, .25, .25, .2])
    cat = rng.choice(["Electronics", "Furniture", "Office", "Clothing"], n, p=[.3, .2, .3, .2])
    base = {"Electronics": 320, "Furniture": 210, "Office": 40, "Clothing": 65}
    price = np.array([base[c] for c in cat]) * rng.uniform(.8, 1.25, n)
    units = rng.poisson(4, n) + 1
    discount = rng.choice([0, 0.05, 0.1, 0.2], n, p=[.5, .2, .2, .1])
    season = 1 + 0.25 * np.sin((dates.month.to_numpy() - 3) / 12 * 2 * np.pi)
    revenue = units * price * (1 - discount) * season
    df = pd.DataFrame({
        "order_date": dates, "region": region, "category": cat,
        "segment": rng.choice(["Consumer", "Corporate", "Small business"], n),
        "units": units, "unit_price": price.round(2), "discount": discount,
        "revenue": revenue.round(2),
        "satisfaction": rng.integers(1, 6, n).astype(float),
    }).sort_values("order_date").reset_index(drop=True)
    df.loc[rng.choice(n, 60, replace=False), "satisfaction"] = np.nan   # missing values
    df.loc[rng.choice(n, 25, replace=False), "region"] = None
    df.loc[rng.choice(n, 6, replace=False), "revenue"] *= 12            # outliers
    return pd.concat([df, df.sample(15, random_state=1)], ignore_index=True)  # duplicates


def students() -> pd.DataFrame:
    rng = np.random.default_rng(11)
    n = 800
    study = rng.gamma(4, 1.2, n).clip(0, 14)
    attend = rng.uniform(55, 100, n)
    prev = rng.normal(62, 14, n).clip(10, 100)
    sleep = rng.normal(7, 1.1, n).clip(3.5, 10)
    score = 0.28 * prev + 3.1 * study + 0.25 * attend + 0.8 * sleep + rng.normal(0, 5, n) - 12
    score = score.clip(0, 100)
    df = pd.DataFrame({
        "gender": rng.choice(["F", "M"], n), "school": rng.choice(["Public", "Private"], n, p=[.7, .3]),
        "study_hours_week": study.round(1), "attendance_pct": attend.round(1),
        "previous_score": prev.round(1), "sleep_hours": sleep.round(1),
        "final_score": score.round(1), "passed": np.where(score >= 55, "yes", "no"),
    })
    df.loc[rng.choice(n, 40, replace=False), "sleep_hours"] = np.nan
    df.loc[rng.choice(n, 30, replace=False), "previous_score"] = np.nan
    return df


def machines() -> pd.DataFrame:
    rng = np.random.default_rng(21)
    n = 1200
    temp = rng.normal(72, 9, n)
    vib = rng.gamma(3, .8, n)
    pres = rng.normal(30, 4, n)
    rpm = rng.normal(1500, 150, n)
    hours = rng.integers(0, 9000, n)
    z = 0.06 * (temp - 72) + 0.55 * (vib - 2.4) + 0.00018 * (hours - 4500) - 2.2
    fail = (rng.uniform(size=n) < 1 / (1 + np.exp(-z))).astype(int)
    df = pd.DataFrame({
        "machine_type": rng.choice(["Pump", "Compressor", "Turbine"], n),
        "temperature_c": temp.round(1), "vibration_mm_s": vib.round(2),
        "pressure_bar": pres.round(1), "rpm": rpm.round(0), "operating_hours": hours,
        "failure": fail,
    })
    df.loc[rng.choice(n, 50, replace=False), "temperature_c"] = np.nan
    df.loc[rng.choice(n, 35, replace=False), "pressure_bar"] = np.nan
    return df


SAMPLES = {
    "Retail sales (business)": sales,
    "Student performance (education)": students,
    "Machine failures (engineering)": machines,
}
