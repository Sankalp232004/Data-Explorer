from __future__ import annotations

from datetime import datetime, timezone

from data_explorer.profiler import DatasetProfile


def build_markdown_report(dataset_label: str, profile: DatasetProfile) -> str:
    """Render an executive-ready Markdown data-quality audit report."""
    generated = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    lines = [
        f"# Data Quality & Profiling Report — {dataset_label}",
        "",
        f"*Generated:* {generated}",
        "",
        "## Executive Summary",
        "",
        "| Metric | Value |",
        "|---|---|",
        f"| Data Quality Score | **{profile.quality.score:.1f} / 100 (Grade {profile.quality.grade})** |",
        f"| Rows Profiled | {profile.row_count:,} |",
        f"| Columns | {profile.column_count} |",
        f"| Missing Cells | {profile.total_missing_cells:,} ({profile.missing_cell_pct:.2f}%) |",
        f"| Duplicate Rows | {profile.duplicate_row_count:,} ({profile.duplicate_row_pct:.2f}%) |",
        f"| In-Memory Size | {profile.memory_kb:,.1f} KB |",
        "",
        "## Quality Scorecard",
        "",
        "| Dimension | Score | Weight |",
        "|---|---|---|",
        f"| Completeness | {profile.quality.completeness:.1f} | 45% |",
        f"| Uniqueness | {profile.quality.uniqueness:.1f} | 25% |",
        f"| Consistency (Non-constant fields) | {profile.quality.consistency:.1f} | 15% |",
        f"| Outlier Health | {profile.quality.outlier_health:.1f} | 15% |",
        "",
        "## Key Findings",
        "",
    ]
    for item in profile.insights:
        lines.append(f"- {item}")

    lines.extend(
        [
            "",
            "## Column Profile",
            "",
            "| Column | Type | Null % | Unique | Mean / Min | Median / Max | Outliers % |",
            "|---|---|---:|---:|---:|---:|---:|",
        ]
    )
    for col in profile.columns:
        col_a = col.mean if col.mean is not None else (col.min_value if col.min_value is not None else "—")
        col_b = col.median if col.median is not None else (col.max_value if col.max_value is not None else "—")
        lines.append(
            f"| `{col.name}` | {col.inferred_type} | {col.null_pct:.1f}% | {col.unique_count:,} "
            f"| {col_a} | {col_b} | {col.outlier_pct:.1f}% |"
        )

    if profile.top_correlations:
        lines.extend(
            [
                "",
                "## Top Linear Correlations",
                "",
                "| Feature A | Feature B | Pearson r | Strength |",
                "|---|---|---:|---|",
            ]
        )
        for pair in profile.top_correlations:
            lines.append(f"| `{pair.left}` | `{pair.right}` | {pair.coefficient:+.3f} | {pair.strength} |")

    lines.append("")
    return "\n".join(lines)
