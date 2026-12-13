from __future__ import annotations
import json
import time
from pathlib import Path
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
REQUIRED_COLUMNS = ["order_id", "order_date", "product_category", "product_name",
                    "quantity", "unit_price", "discount_rate", "sales", "region"]

def load_settings(path=ROOT / "config" / "settings.json"):
    with open(path, "r", encoding="utf-8") as f:
        cfg = json.load(f)
    n = cfg.get("record_count")
    if not isinstance(n, int) or not 100 <= n <= 1_000_000:
        raise ValueError("record_count must be an integer from 100 to 1,000,000")
    start, end = pd.Timestamp(cfg["date_start"]), pd.Timestamp(cfg["date_end"])
    if start > end:
        raise ValueError("date_start must be on or before date_end")
    return cfg

def generate_sales_data(n=20000, seed=42, date_start="2023-01-01", date_end="2025-12-31"):
    if not isinstance(n, int) or n < 100:
        raise ValueError("n must be an integer >= 100")
    start, end = pd.Timestamp(date_start), pd.Timestamp(date_end)
    if start > end:
        raise ValueError("date_start must be on or before date_end")
    rng = np.random.default_rng(seed)
    days = (end - start).days + 1
    dates = start + pd.to_timedelta(rng.integers(0, days, n), unit="D")
    categories = np.array(["Electronics", "Home & Kitchen", "Fashion", "Books", "Sports"])
    products = {
        "Electronics": ["Wireless Mouse", "Headphones", "Smart Watch", "Keyboard"],
        "Home & Kitchen": ["Mixer", "Storage Box", "Cookware Set", "Desk Lamp"],
        "Fashion": ["T-Shirt", "Sneakers", "Backpack", "Jacket"],
        "Books": ["Data Science Book", "Novel", "Cookbook", "Biography"],
        "Sports": ["Yoga Mat", "Water Bottle", "Cricket Kit", "Running Shoes"]
    }
    category = rng.choice(categories, n)
    product = np.array([rng.choice(products[c]) for c in category])
    region = rng.choice(["South", "North", "West", "East", "Central"], n)
    quantity = rng.integers(1, 8, n)
    price = np.clip(rng.lognormal(4.0, 0.7, n), 50, 50000).round(2)
    discount = rng.choice([0, .05, .10, .15, .20, .25], n,
                          p=[.28, .14, .22, .18, .12, .06])
    season = 1 + .18 * np.sin(2 * np.pi * pd.DatetimeIndex(dates).month / 12)
    category_factor = pd.Series(category).map({
        "Electronics": 1.45, "Home & Kitchen": 1.0, "Fashion": 1.15,
        "Books": .72, "Sports": .92
    }).to_numpy()
    unit_price = price * category_factor * season
    sales = (quantity * unit_price * (1 - discount) * rng.lognormal(0, .12, n)).round(2)
    return pd.DataFrame({
        "order_id": [f"O{i:06d}" for i in range(n)],
        "order_date": pd.to_datetime(dates).strftime("%Y-%m-%d"),
        "product_category": category,
        "product_name": product,
        "quantity": quantity,
        "unit_price": unit_price.round(2),
        "discount_rate": discount,
        "sales": sales,
        "region": region
    })

def validate_sales_data(df):
    missing = set(REQUIRED_COLUMNS) - set(df.columns)
    if missing:
        raise ValueError(f"Missing required columns: {sorted(missing)}")
    if df.empty:
        raise ValueError("Sales dataset is empty")
    for col in ["quantity", "unit_price", "discount_rate", "sales"]:
        if not pd.api.types.is_numeric_dtype(df[col]):
            raise ValueError(f"{col} must be numeric")
        if not np.isfinite(df[col].to_numpy(dtype=float)).all():
            raise ValueError(f"{col} contains non-finite values")
    if (df["quantity"] < 0).any() or (df["unit_price"] < 0).any() or (df["sales"] < 0).any():
        raise ValueError("quantity, unit_price and sales cannot be negative")
    if not df["discount_rate"].between(0, 1).all():
        raise ValueError("discount_rate must be between 0 and 1")
    dates = pd.to_datetime(df["order_date"], errors="coerce")
    if dates.isna().any():
        raise ValueError("order_date contains invalid dates")
    for col in ["product_category", "product_name", "region"]:
        if df[col].isna().any():
            raise ValueError(f"{col} contains missing values")
    return True

def prepare_sales_data(df):
    validate_sales_data(df)
    out = df.copy()
    out["order_date"] = pd.to_datetime(out["order_date"], errors="raise")
    out["year_month"] = out["order_date"].dt.to_period("M").astype(str)
    out["year"] = out["order_date"].dt.year
    out["month"] = out["order_date"].dt.month
    out["gross_sales"] = out["quantity"] * out["unit_price"]
    out["discount_amount"] = out["gross_sales"] * out["discount_rate"]
    return out

def benchmark_pipeline(cfg):
    start = time.perf_counter()
    df = generate_sales_data(cfg["record_count"], cfg["random_seed"],
                             cfg["date_start"], cfg["date_end"])
    generation = time.perf_counter() - start
    t1 = time.perf_counter()
    prepared = prepare_sales_data(df)
    aggregation = prepared.groupby("year_month", as_index=False).agg(
        sales=("sales", "sum"), orders=("order_id", "nunique"))
    analysis = time.perf_counter() - t1
    return {
        "records": len(df),
        "generation_seconds": round(generation, 4),
        "validation_and_aggregation_seconds": round(analysis, 4),
        "total_seconds": round(generation + analysis, 4),
        "monthly_periods": len(aggregation),
        "note": "Measured on the machine running the benchmark; Streamlit rendering and browser/network time are not included."
    }

def run_benchmark(settings_path=ROOT / "config" / "settings.json"):
    cfg = load_settings(settings_path)
    result = benchmark_pipeline(cfg)
    out = ROOT / cfg["output_dir"]
    out.mkdir(parents=True, exist_ok=True)
    (out / "benchmark.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
    df = generate_sales_data(cfg["record_count"], cfg["random_seed"],
                             cfg["date_start"], cfg["date_end"])
    df.to_csv(ROOT / "data" / "historical_sales.csv", index=False)
    print("STREAMLIT SALES DASHBOARD DATA BENCHMARK")
    for key, value in result.items():
        print(f"{key}: {value}")
    print(f"Dataset: {ROOT / 'data' / 'historical_sales.csv'}")
    return result

if __name__ == "__main__":
    run_benchmark()
