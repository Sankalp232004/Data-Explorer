from __future__ import annotations

from pathlib import Path
from typing import Any

import pandas as pd
from flask import (
    Flask,
    Response,
    abort,
    jsonify,
    redirect,
    render_template,
    request,
    session,
    url_for,
)
from werkzeug.exceptions import RequestEntityTooLarge

from data_explorer.charts import (
    SUPPORTED_AGGREGATIONS,
    SUPPORTED_CHART_TYPES,
    ChartRequest,
    build_chart_figure,
    build_correlation_heatmap_html,
    render_chart_html,
)
from data_explorer.config import AppConfig
from data_explorer.profiler import profile_dataframe
from data_explorer.reports import build_markdown_report
from data_explorer.sample_data import list_samples, resolve_sample_path
from data_explorer.storage import (
    StorageError,
    ensure_upload_dir,
    read_csv_safely,
    resolve_upload_path,
    save_csv_upload,
)


def _load_dataset(source_kind: str, identifier: str, cfg: AppConfig) -> tuple[pd.DataFrame, str, Path]:
    if source_kind == "sample":
        sample, path = resolve_sample_path(identifier, cfg.sample_dir)
        return read_csv_safely(path), sample.title, path
    if source_kind == "upload":
        path = resolve_upload_path(identifier, cfg.upload_dir)
        display_names: dict[str, str] = session.get("upload_names", {})
        label = display_names.get(identifier, f"{identifier}.csv")
        return read_csv_safely(path), label, path
    raise StorageError("Invalid dataset source.")


def _default_chart_params(df: pd.DataFrame, profile_dict: dict[str, Any]) -> ChartRequest:
    numeric = profile_dict["numeric_columns"]
    datetime_cols = profile_dict["datetime_columns"]
    categorical = profile_dict["categorical_columns"]

    if datetime_cols and numeric:
        return ChartRequest(chart_type="line", x_axis=datetime_cols[0], y_axis=numeric[0])
    if categorical and numeric:
        return ChartRequest(chart_type="bar", x_axis=categorical[0], y_axis=numeric[0], aggregation="mean")
    if len(numeric) >= 2:
        return ChartRequest(chart_type="scatter", x_axis=numeric[0], y_axis=numeric[1])
    first_col = df.columns[0]
    return ChartRequest(chart_type="histogram", x_axis=first_col)


def create_app(config: AppConfig | None = None) -> Flask:
    cfg = config or AppConfig.from_env()
    project_root = Path(__file__).resolve().parents[2]

    app = Flask(
        __name__,
        template_folder=str(project_root / "templates"),
        static_folder=str(project_root / "static"),
    )
    app.config["MAX_CONTENT_LENGTH"] = cfg.max_content_length
    app.config["SECRET_KEY"] = cfg.secret_key
    app.config["EXPLORER_CFG"] = cfg
    ensure_upload_dir(cfg.upload_dir)

    @app.after_request
    def apply_security_headers(response: Response) -> Response:
        response.headers.setdefault("X-Content-Type-Options", "nosniff")
        response.headers.setdefault("X-Frame-Options", "DENY")
        response.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
        return response

    @app.errorhandler(RequestEntityTooLarge)
    def handle_large_upload(_err: RequestEntityTooLarge):
        max_mb = cfg.max_content_length // (1024 * 1024)
        return (
            render_template(
                "index.html",
                samples=list_samples(),
                max_upload_mb=max_mb,
                upload_error=f"File exceeds the {max_mb} MB upload limit.",
            ),
            413,
        )

    @app.route("/api/health")
    def health() -> Response:
        return jsonify({"status": "ok", "service": "data-explorer"})

    @app.route("/", methods=["GET", "POST"])
    def home():
        max_mb = cfg.max_content_length // (1024 * 1024)
        upload_error: str | None = None

        if request.method == "POST":
            upload = request.files.get("file")
            if upload is None:
                upload_error = "No file was attached to the upload request."
            else:
                try:
                    dataset_id, display_name = save_csv_upload(
                        upload,
                        upload.filename,
                        cfg.upload_dir,
                        allowed_extensions=cfg.allowed_extensions,
                    )
                    names = dict(session.get("upload_names", {}))
                    names[dataset_id] = display_name
                    session["upload_names"] = names
                    return redirect(url_for("explore_upload", dataset_id=dataset_id))
                except StorageError as exc:
                    upload_error = str(exc)

        return render_template(
            "index.html",
            samples=list_samples(),
            max_upload_mb=max_mb,
            upload_error=upload_error,
        ), (400 if upload_error else 200)

    def _render_explorer(source_kind: str, identifier: str):
        try:
            df, label, _path = _load_dataset(source_kind, identifier, cfg)
        except StorageError as exc:
            abort(404, description=str(exc))

        profile = profile_dataframe(df, max_rows=cfg.max_profile_rows)
        profile_dict = profile.to_dict()
        chart_error: str | None = None

        if request.method == "POST":
            req = ChartRequest(
                chart_type=request.form.get("chart_type", "histogram"),
                x_axis=request.form.get("x_axis", df.columns[0]),
                y_axis=request.form.get("y_axis") or None,
                color_by=request.form.get("color_by") or None,
                aggregation=request.form.get("aggregation", "mean"),
            )
            active_tab = "visualize"
        else:
            req = _default_chart_params(df, profile_dict)
            active_tab = "overview"

        plot_html: str | None = None
        try:
            fig = build_chart_figure(df, req)
            plot_html = render_chart_html(fig)
        except ValueError as exc:
            chart_error = str(exc)

        heatmap_html = build_correlation_heatmap_html(df)
        preview_df = df.head(cfg.max_preview_rows)
        table_html = preview_df.to_html(classes="data-table", index=False, border=0, escape=True)

        return render_template(
            "explorer.html",
            source_kind=source_kind,
            identifier=identifier,
            dataset_label=label,
            columns=df.columns.tolist(),
            profile=profile,
            chart_types=SUPPORTED_CHART_TYPES,
            aggregations=SUPPORTED_AGGREGATIONS,
            selected_chart=req,
            plot_html=plot_html,
            chart_error=chart_error,
            heatmap_html=heatmap_html,
            table_html=table_html,
            preview_row_count=len(preview_df),
            active_tab=active_tab,
        )

    @app.route("/explore/sample/<slug>", methods=["GET", "POST"])
    def explore_sample(slug: str):
        return _render_explorer("sample", slug)

    @app.route("/explore/upload/<dataset_id>", methods=["GET", "POST"])
    def explore_upload(dataset_id: str):
        return _render_explorer("upload", dataset_id)

    @app.route("/api/profile/<source_kind>/<identifier>")
    def api_profile(source_kind: str, identifier: str):
        try:
            df, label, _path = _load_dataset(source_kind, identifier, cfg)
        except StorageError as exc:
            return jsonify({"error": str(exc)}), 404
        profile = profile_dataframe(df, max_rows=cfg.max_profile_rows)
        return jsonify({"dataset": label, "profile": profile.to_dict()})

    @app.route("/export/<source_kind>/<identifier>/report.md")
    def export_markdown(source_kind: str, identifier: str):
        try:
            df, label, _path = _load_dataset(source_kind, identifier, cfg)
        except StorageError as exc:
            abort(404, description=str(exc))
        profile = profile_dataframe(df, max_rows=cfg.max_profile_rows)
        markdown = build_markdown_report(label, profile)
        filename = f"{identifier}_data_quality_report.md"
        return Response(
            markdown,
            mimetype="text/markdown; charset=utf-8",
            headers={"Content-Disposition": f'attachment; filename="{filename}"'},
        )

    return app
