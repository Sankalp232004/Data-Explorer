from __future__ import annotations

import math
from dataclasses import asdict, dataclass
from typing import Any

import numpy as np
import pandas as pd


@dataclass(frozen=True)
class QualityBreakdown:
    score: float
    grade: str
    completeness: float
    uniqueness: float
    consistency: float
    outlier_health: float


@dataclass(frozen=True)
class ColumnProfile:
    name: str
    inferred_type: str
    dtype: str
    non_null_count: int
    null_count: int
    null_pct: float
    unique_count: int
    cardinality_pct: float
    mean: float | None = None
    median: float | None = None
    std: float | None = None
    min_value: float | str | None = None
    p25: float | None = None
    p75: float | None = None
    max_value: float | str | None = None
    skewness: float | None = None
    outlier_count: int = 0
    outlier_pct: float = 0.0
    top_values: list[dict[str, Any]] | None = None


@dataclass(frozen=True)
class CorrelationPair:
    left: str
    right: str
    coefficient: float
    strength: str


@dataclass(frozen=True)
class DatasetProfile:
    row_count: int
    column_count: int
    duplicate_row_count: int
    duplicate_row_pct: float
    total_missing_cells: int
    missing_cell_pct: float
    memory_kb: float
    numeric_columns: list[str]
    categorical_columns: list[str]
    datetime_columns: list[str]
    boolean_columns: list[str]
    quality: QualityBreakdown
    columns: list[ColumnProfile]
    top_correlations: list[CorrelationPair]
    correlation_matrix: dict[str, Any] | None
    insights: list[str]

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def _clean_float(value: Any, decimals: int = 4) -> float | None:
    if value is None:
        return None
    try:
        num = float(value)
    except (TypeError, ValueError):
        return None
    if math.isnan(num) or math.isinf(num):
        return None
    return round(num, decimals)


def _infer_semantic_type(series: pd.Series, total_rows: int) -> str:
    if pd.api.types.is_bool_dtype(series):
        return "boolean"
    if pd.api.types.is_datetime64_any_dtype(series):
        return "datetime"
    if pd.api.types.is_numeric_dtype(series):
        unique_non_null = series.dropna().nunique()
        if unique_non_null == 2 and set(series.dropna().unique()).issubset({0, 1}):
            return "boolean"
        return "numeric"

    non_null = series.dropna()
    if non_null.empty:
        return "categorical"

    if pd.api.types.is_object_dtype(series) or pd.api.types.is_string_dtype(series):
        sample = non_null.astype(str).head(200)
        name_hint = str(series.name or "").lower()
        looks_like_date_col = any(tok in name_hint for tok in ("date", "time", "timestamp", "_at"))
        if looks_like_date_col:
            parsed = pd.to_datetime(sample, errors="coerce", format="mixed")
            if parsed.notna().mean() >= 0.8:
                return "datetime"

        if total_rows >= 20 and non_null.nunique() / max(len(non_null), 1) >= 0.95:
            if any(tok in name_hint for tok in ("id", "uuid", "code", "key")):
                return "identifier"

    return "categorical"


def _compute_grade(score: float) -> str:
    if score >= 90:
        return "A"
    if score >= 80:
        return "B"
    if score >= 65:
        return "C"
    if score >= 50:
        return "D"
    return "F"


def _correlation_strength(r: float) -> str:
    abs_r = abs(r)
    if abs_r >= 0.8:
        return "Very strong"
    if abs_r >= 0.6:
        return "Strong"
    if abs_r >= 0.4:
        return "Moderate"
    return "Weak"


def _iqr_outlier_stats(series: pd.Series) -> tuple[int, float]:
    clean = pd.to_numeric(series, errors="coerce").dropna()
    if len(clean) < 8:
        return 0, 0.0
    q1 = clean.quantile(0.25)
    q3 = clean.quantile(0.75)
    iqr = q3 - q1
    if iqr <= 0:
        return 0, 0.0
    lower = q1 - 1.5 * iqr
    upper = q3 + 1.5 * iqr
    count = int(((clean < lower) | (clean > upper)).sum())
    pct = round((count / len(clean)) * 100, 2)
    return count, pct


def _build_insights(
    df: pd.DataFrame,
    columns: list[ColumnProfile],
    duplicate_pct: float,
    missing_pct: float,
    top_corrs: list[CorrelationPair],
) -> list[str]:
    insights: list[str] = []
    if df.empty:
        return ["Dataset contains zero rows; add records to compute diagnostics."]

    if missing_pct == 0:
        insights.append("Completeness is 100% — no missing values detected across any column.")
    elif missing_pct >= 10:
        worst = sorted(columns, key=lambda c: c.null_pct, reverse=True)[:2]
        details = ", ".join(f"{c.name} ({c.null_pct:.1f}%)" for c in worst if c.null_pct > 0)
        insights.append(f"High missingness ({missing_pct:.1f}% overall). Priority remediation columns: {details}.")
    else:
        worst = max(columns, key=lambda c: c.null_pct)
        if worst.null_pct > 0:
            insights.append(
                f"Low overall missingness ({missing_pct:.1f}%). Highest null share is in '{worst.name}' ({worst.null_pct:.1f}%)."
            )

    if duplicate_pct > 0:
        insights.append(
            f"{duplicate_pct:.2f}% of rows are exact duplicates; deduplicate before computing KPI totals or training models."
        )

    constant_cols = [c.name for c in columns if c.unique_count <= 1 and c.non_null_count > 0]
    if constant_cols:
        insights.append(
            f"Constant/zero-variance fields detected ({', '.join(constant_cols[:4])}); consider dropping from modeling features."
        )

    skewed = [c for c in columns if c.skewness is not None and abs(c.skewness) >= 1.5]
    if skewed:
        skewed_names = ", ".join(f"{c.name} (skew {c.skewness:.2f})" for c in skewed[:3])
        insights.append(f"Strongly skewed distributions found: {skewed_names}. Log/Box-Cox scaling may improve linear fits.")

    outlier_heavy = [c for c in columns if c.outlier_pct >= 5.0]
    if outlier_heavy:
        names = ", ".join(f"{c.name} ({c.outlier_pct:.1f}%)" for c in outlier_heavy[:3])
        insights.append(f"Elevated IQR outlier rates in {names}; validate whether spikes represent data errors or true tail events.")

    if top_corrs:
        lead = top_corrs[0]
        direction = "positive" if lead.coefficient > 0 else "negative"
        insights.append(
            f"Strongest linear relationship: '{lead.left}' vs '{lead.right}' (r = {lead.coefficient:.2f}, {lead.strength.lower()} {direction})."
        )

    return insights


def profile_dataframe(df: pd.DataFrame, max_rows: int | None = None) -> DatasetProfile:
    """Compute data-quality scoring, per-column statistics, correlations, and insights."""
    working = df.head(max_rows).copy() if max_rows and len(df) > max_rows else df.copy()
    row_count = int(len(working))
    column_count = int(working.shape[1])

    if column_count == 0 or row_count == 0:
        empty_quality = QualityBreakdown(
            score=0.0, grade="F", completeness=0.0, uniqueness=0.0, consistency=0.0, outlier_health=0.0
        )
        return DatasetProfile(
            row_count=row_count,
            column_count=column_count,
            duplicate_row_count=0,
            duplicate_row_pct=0.0,
            total_missing_cells=0,
            missing_cell_pct=0.0,
            memory_kb=0.0,
            numeric_columns=[],
            categorical_columns=[],
            datetime_columns=[],
            boolean_columns=[],
            quality=empty_quality,
            columns=[],
            top_correlations=[],
            correlation_matrix=None,
            insights=["Dataset contains no records to profile."],
        )

    duplicate_count = int(working.duplicated().sum())
    duplicate_pct = round((duplicate_count / row_count) * 100, 2)
    total_cells = row_count * column_count
    total_missing = int(working.isna().sum().sum())
    missing_pct = round((total_missing / total_cells) * 100, 2)
    memory_kb = round(float(working.memory_usage(deep=True).sum()) / 1024.0, 1)

    numeric_cols: list[str] = []
    categorical_cols: list[str] = []
    datetime_cols: list[str] = []
    boolean_cols: list[str] = []
    col_profiles: list[ColumnProfile] = []
    outlier_pcts: list[float] = []
    constant_count = 0

    for col in working.columns:
        series = working[col]
        semantic = _infer_semantic_type(series, row_count)
        null_count = int(series.isna().sum())
        non_null_count = row_count - null_count
        null_pct = round((null_count / row_count) * 100, 2)
        unique_count = int(series.dropna().nunique())
        cardinality_pct = round((unique_count / max(non_null_count, 1)) * 100, 2)

        if unique_count <= 1:
            constant_count += 1

        if semantic == "numeric":
            numeric_cols.append(col)
            num_series = pd.to_numeric(series, errors="coerce").replace([np.inf, -np.inf], np.nan).dropna()
            outlier_count, outlier_pct = _iqr_outlier_stats(num_series)
            outlier_pcts.append(outlier_pct)
            col_profiles.append(
                ColumnProfile(
                    name=col,
                    inferred_type=semantic,
                    dtype=str(series.dtype),
                    non_null_count=non_null_count,
                    null_count=null_count,
                    null_pct=null_pct,
                    unique_count=unique_count,
                    cardinality_pct=cardinality_pct,
                    mean=_clean_float(num_series.mean()) if not num_series.empty else None,
                    median=_clean_float(num_series.median()) if not num_series.empty else None,
                    std=_clean_float(num_series.std()) if len(num_series) > 1 else 0.0,
                    min_value=_clean_float(num_series.min()) if not num_series.empty else None,
                    p25=_clean_float(num_series.quantile(0.25)) if not num_series.empty else None,
                    p75=_clean_float(num_series.quantile(0.75)) if not num_series.empty else None,
                    max_value=_clean_float(num_series.max()) if not num_series.empty else None,
                    skewness=_clean_float(num_series.skew(), decimals=3) if len(num_series) > 2 else None,
                    outlier_count=outlier_count,
                    outlier_pct=outlier_pct,
                )
            )
        elif semantic == "datetime":
            datetime_cols.append(col)
            parsed = pd.to_datetime(series, errors="coerce", format="mixed").dropna()
            col_profiles.append(
                ColumnProfile(
                    name=col,
                    inferred_type=semantic,
                    dtype=str(series.dtype),
                    non_null_count=non_null_count,
                    null_count=null_count,
                    null_pct=null_pct,
                    unique_count=unique_count,
                    cardinality_pct=cardinality_pct,
                    min_value=parsed.min().strftime("%Y-%m-%d") if not parsed.empty else None,
                    max_value=parsed.max().strftime("%Y-%m-%d") if not parsed.empty else None,
                )
            )
        else:
            if semantic == "boolean":
                boolean_cols.append(col)
            else:
                categorical_cols.append(col)
            counts = series.dropna().astype(str).value_counts().head(5)
            top_values = [
                {
                    "value": idx[:60],
                    "count": int(cnt),
                    "pct": round((int(cnt) / max(non_null_count, 1)) * 100, 1),
                }
                for idx, cnt in counts.items()
            ]
            col_profiles.append(
                ColumnProfile(
                    name=col,
                    inferred_type=semantic,
                    dtype=str(series.dtype),
                    non_null_count=non_null_count,
                    null_count=null_count,
                    null_pct=null_pct,
                    unique_count=unique_count,
                    cardinality_pct=cardinality_pct,
                    top_values=top_values,
                )
            )

    # Correlations across numeric columns (cap to 15 widest-variance fields for clarity).
    top_corrs: list[CorrelationPair] = []
    corr_payload: dict[str, Any] | None = None
    if len(numeric_cols) >= 2:
        corr_candidates = working[numeric_cols].apply(pd.to_numeric, errors="coerce")
        valid_cols = [c for c in numeric_cols if corr_candidates[c].nunique(dropna=True) > 1][:15]
        if len(valid_cols) >= 2:
            corr_df = corr_candidates[valid_cols].corr(method="pearson").fillna(0.0).round(3)
            corr_payload = {
                "columns": valid_cols,
                "values": corr_df.values.tolist(),
            }
            pairs: list[CorrelationPair] = []
            for i in range(len(valid_cols)):
                for j in range(i + 1, len(valid_cols)):
                    r = float(corr_df.iloc[i, j])
                    pairs.append(
                        CorrelationPair(
                            left=valid_cols[i],
                            right=valid_cols[j],
                            coefficient=round(r, 3),
                            strength=_correlation_strength(r),
                        )
                    )
            top_corrs = sorted(pairs, key=lambda p: abs(p.coefficient), reverse=True)[:8]

    # Composite Data Quality Score (weighted 0-100).
    completeness = round(max(0.0, 100.0 - missing_pct), 1)
    uniqueness = round(max(0.0, 100.0 - duplicate_pct), 1)
    consistency = round(max(0.0, 100.0 - (constant_count / column_count) * 100.0), 1)
    mean_outlier_pct = float(np.mean(outlier_pcts)) if outlier_pcts else 0.0
    outlier_health = round(max(0.0, 100.0 - min(mean_outlier_pct * 2.5, 100.0)), 1)
    composite = round(
        0.45 * completeness + 0.25 * uniqueness + 0.15 * consistency + 0.15 * outlier_health,
        1,
    )
    quality = QualityBreakdown(
        score=composite,
        grade=_compute_grade(composite),
        completeness=completeness,
        uniqueness=uniqueness,
        consistency=consistency,
        outlier_health=outlier_health,
    )

    insights = _build_insights(working, col_profiles, duplicate_pct, missing_pct, top_corrs)

    return DatasetProfile(
        row_count=row_count,
        column_count=column_count,
        duplicate_row_count=duplicate_count,
        duplicate_row_pct=duplicate_pct,
        total_missing_cells=total_missing,
        missing_cell_pct=missing_pct,
        memory_kb=memory_kb,
        numeric_columns=numeric_cols,
        categorical_columns=categorical_cols,
        datetime_columns=datetime_cols,
        boolean_columns=boolean_cols,
        quality=quality,
        columns=col_profiles,
        top_correlations=top_corrs,
        correlation_matrix=corr_payload,
        insights=insights,
    )
