"""Generate deterministic synthetic sample datasets bundled with Data Explorer."""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

OUT_DIR = Path(__file__).resolve().parents[1] / "sample_data"


def build_retail_operations(seed: int = 42, n_rows: int = 600) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    dates = pd.date_range("2025-01-01", periods=365, freq="D")
    regions = ["West", "North", "South", "East"]
    categories = ["Electronics", "Apparel", "Home & Kitchen", "Personal Care", "Grocery"]
    channels = ["Online", "Retail Store", "Marketplace", "B2B Wholesale"]
    base_prices = {
        "Electronics": 180.0,
        "Apparel": 48.0,
        "Home & Kitchen": 74.0,
        "Personal Care": 24.0,
        "Grocery": 16.0,
    }

    category_col = rng.choice(categories, size=n_rows, p=[0.22, 0.24, 0.18, 0.16, 0.20])
    units = rng.integers(1, 14, size=n_rows)
    unit_price = np.array([max(5.0, rng.normal(base_prices[c], base_prices[c] * 0.25)) for c in category_col])
    discount_pct = np.round(rng.choice([0, 5, 10, 15, 25, 35], size=n_rows, p=[0.35, 0.2, 0.2, 0.13, 0.08, 0.04]), 1)
    revenue = np.round(units * unit_price * (1 - discount_pct / 100.0), 2)
    margin_pct = np.clip(np.round(rng.normal(34 - discount_pct * 0.55, 6.5, size=n_rows), 1), 2.0, 62.0)
    fulfillment_days = np.clip(np.round(rng.gamma(shape=2.6, scale=1.4, size=n_rows), 1), 0.5, 18.0)

    df = pd.DataFrame(
        {
            "order_id": [f"ORD-{10000 + i}" for i in range(n_rows)],
            "order_date": rng.choice(dates, size=n_rows).astype("datetime64[D]").astype(str),
            "region": rng.choice(regions, size=n_rows, p=[0.34, 0.28, 0.24, 0.14]),
            "channel": rng.choice(channels, size=n_rows, p=[0.42, 0.30, 0.18, 0.10]),
            "category": category_col,
            "units_sold": units,
            "unit_price_usd": np.round(unit_price, 2),
            "discount_pct": discount_pct,
            "revenue_usd": revenue,
            "gross_margin_pct": margin_pct,
            "fulfillment_days": fulfillment_days,
        }
    )

    # Inject realistic data quality defects: missing values, outliers, and duplicates.
    df.loc[rng.choice(n_rows, size=24, replace=False), "discount_pct"] = np.nan
    df.loc[rng.choice(n_rows, size=18, replace=False), "fulfillment_days"] = np.nan
    df.loc[rng.choice(n_rows, size=12, replace=False), "region"] = np.nan
    spike_idx = rng.choice(n_rows, size=6, replace=False)
    df.loc[spike_idx, "revenue_usd"] = np.round(df.loc[spike_idx, "revenue_usd"] * 4.5, 2)
    dupes = df.sample(n=8, random_state=seed)
    return pd.concat([df, dupes], ignore_index=True)


def build_clinic_opd(seed: int = 7, n_rows: int = 480) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    dates = pd.date_range("2025-07-01", periods=180, freq="D")
    departments = ["General Medicine", "Cardiology", "Pediatrics", "Orthopedics", "Dermatology"]
    priorities = ["Routine", "Priority", "Urgent"]
    payers = ["Self-Pay", "Private Insurance", "Corporate TPA", "Government Scheme"]

    dept = rng.choice(departments, size=n_rows, p=[0.34, 0.18, 0.20, 0.16, 0.12])
    priority = rng.choice(priorities, size=n_rows, p=[0.62, 0.28, 0.10])
    age = np.clip(np.round(rng.normal(41, 18, size=n_rows)), 1, 92).astype(int)
    wait_base = np.where(priority == "Urgent", 9, np.where(priority == "Priority", 21, 36))
    wait_minutes = np.clip(np.round(wait_base + rng.normal(0, 10, size=n_rows)), 2, 125).astype(int)
    consult_minutes = np.clip(np.round(rng.normal(15, 5, size=n_rows)), 5, 45).astype(int)
    dept_mult = {"General Medicine": 1.0, "Cardiology": 2.4, "Pediatrics": 1.1, "Orthopedics": 1.9, "Dermatology": 1.3}
    charge_inr = np.round(
        np.array([dept_mult[d] for d in dept]) * (550 + consult_minutes * 32 + rng.normal(0, 140, size=n_rows)),
        0,
    )
    charge_inr = np.clip(charge_inr, 300, 9500)
    follow_up = rng.binomial(1, p=np.where(priority == "Urgent", 0.72, 0.34), size=n_rows)

    df = pd.DataFrame(
        {
            "visit_id": [f"OPD-{5000 + i}" for i in range(n_rows)],
            "visit_date": rng.choice(dates, size=n_rows).astype("datetime64[D]").astype(str),
            "department": dept,
            "triage_priority": priority,
            "payer_type": rng.choice(payers, size=n_rows, p=[0.40, 0.32, 0.18, 0.10]),
            "patient_age": age,
            "wait_time_min": wait_minutes,
            "consult_duration_min": consult_minutes,
            "billed_charge_inr": charge_inr,
            "follow_up_required": follow_up,
        }
    )

    df.loc[rng.choice(n_rows, size=14, replace=False), "wait_time_min"] = np.nan
    df.loc[rng.choice(n_rows, size=10, replace=False), "payer_type"] = np.nan
    return df


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    build_retail_operations().to_csv(OUT_DIR / "retail_operations.csv", index=False)
    build_clinic_opd().to_csv(OUT_DIR / "clinic_opd_metrics.csv", index=False)
    print(f"Wrote sample CSVs to {OUT_DIR}")


if __name__ == "__main__":
    main()
