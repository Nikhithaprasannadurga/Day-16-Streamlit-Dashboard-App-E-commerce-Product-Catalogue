import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import numpy as np
import pandas as pd
import pytest
from src.data_pipeline import generate_sales_data, validate_sales_data, prepare_sales_data, benchmark_pipeline

def test_generates_20000_rows():
    assert len(generate_sales_data(20000, 42)) == 20000

def test_generation_is_reproducible():
    pd.testing.assert_frame_equal(generate_sales_data(150, 5), generate_sales_data(150, 5))

def test_validation_accepts_generated_data():
    assert validate_sales_data(generate_sales_data(150, 1))

def test_preparation_adds_date_and_sales_features():
    result = prepare_sales_data(generate_sales_data(150, 2))
    assert {"year_month", "gross_sales", "discount_amount"} <= set(result.columns)

def test_rejects_missing_column():
    df = generate_sales_data(150, 1).drop(columns=["sales"])
    with pytest.raises(ValueError):
        validate_sales_data(df)

def test_rejects_invalid_date():
    df = generate_sales_data(150, 1)
    df.loc[0, "order_date"] = "not-a-date"
    with pytest.raises(ValueError):
        prepare_sales_data(df)

def test_rejects_nan_sales():
    df = generate_sales_data(150, 1)
    df.loc[0, "sales"] = np.nan
    with pytest.raises(ValueError):
        validate_sales_data(df)

def test_rejects_invalid_discount():
    df = generate_sales_data(150, 1)
    df.loc[0, "discount_rate"] = 1.1
    with pytest.raises(ValueError):
        validate_sales_data(df)

def test_benchmark_handles_configured_rows():
    cfg = {"record_count": 200, "random_seed": 42,
           "date_start": "2023-01-01", "date_end": "2023-12-31"}
    result = benchmark_pipeline(cfg)
    assert result["records"] == 200
    assert result["total_seconds"] >= 0
