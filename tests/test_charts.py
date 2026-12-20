import pandas as pd
import pytest

from data_explorer.charts import ChartRequest, build_chart_figure


def _sample_df() -> pd.DataFrame:
    return pd.DataFrame(
        {
            "date": pd.date_range("2025-01-01", periods=15).astype(str),
            "category": ["North", "South", "West"] * 5,
            "units": list(range(1, 16)),
            "revenue": [x * 12.5 for x in range(1, 16)],
        }
    )


@pytest.mark.parametrize(
    "req",
    [
        ChartRequest(chart_type="histogram", x_axis="units"),
        ChartRequest(chart_type="box", x_axis="category", y_axis="revenue"),
        ChartRequest(chart_type="scatter", x_axis="units", y_axis="revenue"),
        ChartRequest(chart_type="bar", x_axis="category", y_axis="revenue", aggregation="sum"),
        ChartRequest(chart_type="line", x_axis="date", y_axis="revenue"),
        ChartRequest(chart_type="heatmap", x_axis=""),
    ],
)
def test_supported_charts_build_figures(req: ChartRequest):
    fig = build_chart_figure(_sample_df(), req)
    assert len(fig.data) >= 1


def test_chart_validation_rejects_bad_inputs():
    df = _sample_df()
    with pytest.raises(ValueError):
        build_chart_figure(df, ChartRequest(chart_type="pie", x_axis="category", y_axis="units"))
    with pytest.raises(ValueError):
        build_chart_figure(df, ChartRequest(chart_type="bar", x_axis="missing_col", y_axis="units"))
    with pytest.raises(ValueError):
        build_chart_figure(df, ChartRequest(chart_type="scatter", x_axis="category", y_axis="date"))
