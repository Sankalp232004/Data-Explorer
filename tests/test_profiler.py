import numpy as np
import pandas as pd

from data_explorer.profiler import profile_dataframe


def test_profile_handles_empty_dataframe():
    profile = profile_dataframe(pd.DataFrame())
    assert profile.row_count == 0
    assert profile.column_count == 0
    assert profile.quality.grade == "F"
    assert profile.insights


def test_profile_scores_clean_dataset_high():
    df = pd.DataFrame(
        {
            "order_date": pd.date_range("2025-01-01", periods=30).astype(str),
            "segment": ["A", "B", "C"] * 10,
            "units": np.arange(1, 31, dtype=float),
            "revenue": np.arange(1, 31, dtype=float) * 10.0,
        }
    )
    profile = profile_dataframe(df)
    assert profile.row_count == 30
    assert profile.missing_cell_pct == 0.0
    assert profile.duplicate_row_count == 0
    assert profile.quality.score >= 95.0
    assert profile.quality.grade == "A"
    assert "order_date" in profile.datetime_columns
    assert profile.top_correlations
    assert abs(profile.top_correlations[0].coefficient - 1.0) < 1e-6


def test_profile_detects_missing_duplicates_constant_and_outliers():
    base = pd.DataFrame(
        {
            "amount": [10.0] * 18 + [500.0, np.nan],
            "flag": ["same"] * 20,
            "cat": ["x", "y"] * 10,
        }
    )
    df = pd.concat([base, base.iloc[[0, 1]]], ignore_index=True)
    profile = profile_dataframe(df)

    assert profile.duplicate_row_count >= 2
    assert profile.total_missing_cells == 1
    assert any("constant" in msg.lower() for msg in profile.insights)
    assert profile.quality.completeness < 100.0
    assert profile.quality.uniqueness < 100.0
    assert profile.quality.consistency < 100.0
