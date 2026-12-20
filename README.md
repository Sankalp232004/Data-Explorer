# Data Explorer

Self-service CSV data-quality auditing, statistical profiling, and interactive exploratory analytics built with Flask, pandas, and Plotly.

![CI](https://img.shields.io/badge/CI-pytest%20%2B%20ruff-0ea5e9)
![Python](https://img.shields.io/badge/Python-3.10%2B-3776ab)
![Flask](https://img.shields.io/badge/Flask-3.1-000000)

## What It Does

Upload any UTF-8 or Latin-1 CSV (or launch one of the two bundled synthetic business datasets) to produce:

- **Composite Data Quality Score (0–100, Grade A–F)** weighted across completeness (45%), uniqueness (25%), consistency (15%), and IQR outlier health (15%).
- **Per-Column Statistical Profile** with semantic type inference (`numeric`, `categorical`, `datetime`, `boolean`, `identifier`), missingness, cardinality, quartiles, skewness, and IQR outlier rates.
- **Automated Diagnostics** summarizing priority missing-value columns, duplicate rows, zero-variance fields, skewed distributions, outlier spikes, and top linear relationships.
- **Interactive Chart Studio** supporting histograms, box plots, scatter plots with linear fit, aggregated top-N bar charts (`mean`, `sum`, `median`, `count`), rolling-average line charts, and Pearson correlation heatmaps.
- **Audit-Ready Exports** via downloadable Markdown quality reports (`/export/<source>/<id>/report.md`) and a REST JSON profile API (`/api/profile/<source>/<id>`).

## Architecture

```text
app.py                         # WSGI / local entrypoint (gunicorn app:app)
src/data_explorer/
├── app.py                     # Flask application factory, routes, security headers
├── config.py                  # Environment-driven AppConfig
├── storage.py                 # Safe UUID upload storage, path-traversal checks, CSV fallback
├── sample_data.py             # Bundled synthetic enterprise datasets
├── profiler.py                # Data quality scoring, column profiling, correlation matrix
├── charts.py                  # Validated Plotly figure builders
└── reports.py                 # Markdown audit report renderer
scripts/generate_samples.py    # Deterministic sample CSV generator
templates/ & static/           # Responsive tabbed studio UI
tests/                         # pytest unit, security, and route integration tests
```

## Security Controls

- Uploaded files are validated for extension and parseability before persistence.
- Stored filenames use opaque 12-hex-character UUID identifiers; `resolve_upload_path()` enforces regex validation and `Path.is_relative_to()` containment against directory traversal.
- `MAX_CONTENT_LENGTH` caps upload size (default 10 MB, configurable via `DATA_EXPLORER_MAX_UPLOAD_MB`).
- Responses include `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, and `Referrer-Policy: strict-origin-when-cross-origin`.
- Table previews HTML-escape cell contents; CSV export helpers neutralize formula-injection prefixes.
- Flask debug mode defaults to `False` and is gated behind `FLASK_DEBUG`.

## Quickstart

### Local

```bash
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements-dev.txt
python scripts/generate_samples.py
python app.py
```

Open `http://127.0.0.1:5000`.

### Docker

```bash
docker build -t data-explorer .
docker run -p 8000:8000 data-explorer
```

## Testing & Linting

```bash
ruff check src tests app.py
pytest -q
```

## API Reference

| Endpoint | Method | Description |
|---|---|---|
| `/api/health` | `GET` | Service readiness probe |
| `/explore/sample/<slug>` | `GET`, `POST` | Open bundled sample dataset (`retail-operations`, `clinic-opd`) |
| `/explore/upload/<dataset_id>` | `GET`, `POST` | Open uploaded dataset workspace |
| `/api/profile/<source>/<id>` | `GET` | Full JSON data-quality & statistical profile |
| `/export/<source>/<id>/report.md` | `GET` | Downloadable Markdown executive audit report |

## Configuration

| Variable | Default | Purpose |
|---|---|---|
| `DATA_EXPLORER_UPLOAD_DIR` | `./uploads` | Directory for uploaded CSV files |
| `DATA_EXPLORER_MAX_UPLOAD_MB` | `10` | Maximum CSV upload size in MB |
| `SECRET_KEY` | Random per process | Flask session signing key |
| `FLASK_DEBUG` | `false` | Enable debug mode only in local development |

## Notes on Sample Data

The bundled datasets (`sample_data/retail_operations.csv` and `sample_data/clinic_opd_metrics.csv`) are **synthetic** extracts generated deterministically by `scripts/generate_samples.py` with realistic missing values, duplicates, and outliers for demonstration purposes.
