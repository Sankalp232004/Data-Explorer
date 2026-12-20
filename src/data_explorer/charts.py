from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go

SUPPORTED_CHART_TYPES = ("histogram", "box", "scatter", "bar", "line", "heatmap")
SUPPORTED_AGGREGATIONS = ("mean", "sum", "median", "count")

_BASE_LAYOUT: dict[str, Any] = {
    "paper_bgcolor": "rgba(0,0,0,0)",
    "plot_bgcolor": "rgba(15,23,42,0.45)",
    "font": {"family": "Space Grotesk, Inter, system-ui, sans-serif", "color": "#e2e8f0", "size": 12},
    "margin": {"l": 56, "r": 24, "t": 54, "b": 56},
    "xaxis": {"gridcolor": "rgba(148,163,184,0.12)", "zerolinecolor": "rgba(148,163,184,0.2)"},
    "yaxis": {"gridcolor": "rgba(148,163,184,0.12)", "zerolinecolor": "rgba(148,163,184,0.2)"},
    "colorway": ["#38bdf8", "#f59e0b", "#34d399", "#a78bfa", "#fb7185", "#22d3ee"],
}


@dataclass(frozen=True)
class ChartRequest:
    chart_type: str
    x_axis: str
    y_axis: str | None = None
    color_by: str | None = None
    aggregation: str = "mean"
    top_n: int = 15


def _apply_theme(fig: go.Figure, title: str) -> go.Figure:
    fig.update_layout(**_BASE_LAYOUT, title={"text": title, "font": {"size": 16, "color": "#f8fafc"}})
    return fig


def _safe_color_col(df: pd.DataFrame, color_by: str | None) -> str | None:
    if color_by and color_by in df.columns and df[color_by].nunique(dropna=True) <= 12:
        return color_by
    return None


def build_chart_figure(df: pd.DataFrame, req: ChartRequest) -> go.Figure:
    """Create a validated, themed Plotly figure from a DataFrame and chart request."""
    chart_type = req.chart_type.lower().strip()
    if chart_type not in SUPPORTED_CHART_TYPES:
        raise ValueError(f"Unsupported chart type: {req.chart_type}")

    if chart_type == "heatmap":
        num_df = df.select_dtypes(include="number")
        if num_df.shape[1] < 2:
            raise ValueError("Correlation heatmap requires at least two numeric columns.")
        cols = [c for c in num_df.columns if num_df[c].nunique(dropna=True) > 1][:15]
        if len(cols) < 2:
            raise ValueError("Need at least two non-constant numeric columns for a heatmap.")
        corr = num_df[cols].corr(method="pearson").round(2)
        fig = px.imshow(
            corr,
            text_auto=True,
            zmin=-1,
            zmax=1,
            color_continuous_scale="RdBu_r",
            aspect="auto",
        )
        return _apply_theme(fig, "Pearson Correlation Matrix")

    if req.x_axis not in df.columns:
        raise ValueError(f"Unknown X-axis column: {req.x_axis}")

    color_col = _safe_color_col(df, req.color_by)

    if chart_type == "histogram":
        fig = px.histogram(df.dropna(subset=[req.x_axis]), x=req.x_axis, color=color_col, nbins=35, opacity=0.85)
        return _apply_theme(fig, f"Distribution of {req.x_axis}")

    if chart_type == "box":
        y_col = req.y_axis if req.y_axis and req.y_axis in df.columns else req.x_axis
        x_arg = req.x_axis if req.y_axis and req.y_axis != req.x_axis else None
        plot_df = df.copy()
        plot_df[y_col] = pd.to_numeric(plot_df[y_col], errors="coerce")
        plot_df = plot_df.dropna(subset=[y_col])
        if plot_df.empty:
            raise ValueError(f"Column '{y_col}' has no numeric values for a box plot.")
        if x_arg and plot_df[x_arg].nunique(dropna=True) > 15:
            top_vals = plot_df[x_arg].value_counts().head(15).index
            plot_df = plot_df[plot_df[x_arg].isin(top_vals)]
        fig = px.box(plot_df, x=x_arg, y=y_col, color=color_col, points="outliers")
        title = f"{y_col} by {x_arg}" if x_arg else f"Spread of {y_col}"
        return _apply_theme(fig, title)

    if not req.y_axis or req.y_axis not in df.columns:
        raise ValueError(f"Select a valid Y-axis column for a {chart_type} chart.")

    if chart_type == "scatter":
        plot_df = df.copy()
        plot_df[req.x_axis] = pd.to_numeric(plot_df[req.x_axis], errors="coerce")
        plot_df[req.y_axis] = pd.to_numeric(plot_df[req.y_axis], errors="coerce")
        plot_df = plot_df.dropna(subset=[req.x_axis, req.y_axis])
        if plot_df.empty:
            raise ValueError("Scatter plot requires numeric values on both X and Y axes.")
        if len(plot_df) > 5000:
            plot_df = plot_df.sample(5000, random_state=42)

        fig = px.scatter(plot_df, x=req.x_axis, y=req.y_axis, color=color_col, opacity=0.72)
        if color_col is None and len(plot_df) >= 3 and plot_df[req.x_axis].nunique() > 1:
            x_vals = plot_df[req.x_axis].to_numpy(dtype=float)
            y_vals = plot_df[req.y_axis].to_numpy(dtype=float)
            slope, intercept = np.polyfit(x_vals, y_vals, 1)
            order = np.argsort(x_vals)
            fig.add_trace(
                go.Scatter(
                    x=x_vals[order],
                    y=slope * x_vals[order] + intercept,
                    mode="lines",
                    name="Linear fit",
                    line={"color": "#f59e0b", "width": 2, "dash": "dash"},
                )
            )
        return _apply_theme(fig, f"{req.y_axis} vs. {req.x_axis}")

    if chart_type == "bar":
        agg = req.aggregation if req.aggregation in SUPPORTED_AGGREGATIONS else "mean"
        top_n = min(max(req.top_n, 5), 40)
        plot_df = df.copy()
        if agg == "count":
            grouped = plot_df.groupby(req.x_axis, dropna=False)[req.y_axis].count().reset_index(name="value")
            y_label = f"Count of {req.y_axis}"
        else:
            plot_df[req.y_axis] = pd.to_numeric(plot_df[req.y_axis], errors="coerce")
            plot_df = plot_df.dropna(subset=[req.y_axis])
            if plot_df.empty:
                raise ValueError(f"Column '{req.y_axis}' contains no numeric values to aggregate.")
            grouped = plot_df.groupby(req.x_axis, dropna=False)[req.y_axis].agg(agg).reset_index(name="value")
            y_label = f"{agg.title()} of {req.y_axis}"

        grouped = grouped.sort_values("value", ascending=False).head(top_n)
        fig = px.bar(grouped, x=req.x_axis, y="value", labels={"value": y_label}, text_auto=".2s")
        fig.update_traces(marker_color="#38bdf8", textposition="outside")
        return _apply_theme(fig, f"{y_label} by {req.x_axis} (Top {len(grouped)})")

    # Line chart with datetime parsing and aggregation for duplicate x values.
    plot_df = df.copy()
    name_hint = req.x_axis.lower()
    is_date = any(tok in name_hint for tok in ("date", "time", "month", "period"))
    if is_date:
        plot_df[req.x_axis] = pd.to_datetime(plot_df[req.x_axis], errors="coerce", format="mixed")
    else:
        converted = pd.to_numeric(plot_df[req.x_axis], errors="coerce")
        if converted.notna().any():
            plot_df[req.x_axis] = converted

    plot_df[req.y_axis] = pd.to_numeric(plot_df[req.y_axis], errors="coerce")
    plot_df = plot_df.dropna(subset=[req.x_axis, req.y_axis])
    if plot_df.empty:
        raise ValueError("Line chart requires valid X values and numeric Y values.")

    if plot_df[req.x_axis].duplicated().any():
        plot_df = plot_df.groupby(req.x_axis, as_index=False)[req.y_axis].mean()

    plot_df = plot_df.sort_values(req.x_axis)
    fig = px.line(plot_df, x=req.x_axis, y=req.y_axis, markers=len(plot_df) <= 60)
    if len(plot_df) >= 7:
        window = min(7, max(3, len(plot_df) // 8))
        fig.add_trace(
            go.Scatter(
                x=plot_df[req.x_axis],
                y=plot_df[req.y_axis].rolling(window=window, min_periods=1).mean(),
                mode="lines",
                name=f"{window}-pt rolling avg",
                line={"color": "#f59e0b", "width": 2},
            )
        )
    return _apply_theme(fig, f"{req.y_axis} over {req.x_axis}")


def render_chart_html(fig: go.Figure) -> str:
    return fig.to_html(
        full_html=False,
        include_plotlyjs="cdn",
        config={"responsive": True, "displaylogo": False},
    )


def build_correlation_heatmap_html(df: pd.DataFrame) -> str | None:
    try:
        fig = build_chart_figure(df, ChartRequest(chart_type="heatmap", x_axis=""))
    except ValueError:
        return None
    return render_chart_html(fig)
