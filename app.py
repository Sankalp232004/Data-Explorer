import os
from datetime import datetime

import pandas as pd
import plotly.express as px
from flask import Flask, jsonify, redirect, render_template, request, url_for

app = Flask(__name__)
UPLOAD_FOLDER = 'uploads'
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER
os.makedirs(UPLOAD_FOLDER, exist_ok=True)

PROFILE = {
    "name": "Sankalp Mishra",
    "tagline": "Creative Data Explorer",
    "location": "Mumbai, India",
    "availability": "Curating playful analytics sandboxes and rapid insight demos",
    "headline": (
        "I craft welcoming playgrounds for messy CSVs, giving every dataset a stage to surprise us."
    ),
}

IMPACT_METRICS = [
    {"label": "Datasets Explored", "value": "410+", "context": "hands-on profiling sessions"},
    {"label": "Visualization Presets", "value": "28", "context": "ready-to-run stories"},
    {"label": "Load To Insight", "value": "< 3 min", "context": "upload to sketch"},
    {"label": "Idea Sparks", "value": "∞", "context": "prompts generated"},
]

VALUE_PILLARS = [
    {
        "title": "Rapid Profiling",
        "copy": "Smart defaults surface ranges, gaps, and grain so you can steer faster.",
    },
    {
        "title": "Visual Synths",
        "copy": "Layered charts turn raw columns into evolving storyboards.",
    },
    {
        "title": "Narrative Hooks",
        "copy": "Micro-copy, titles, and annotations invite collaborators into the data.",
    },
]

CASE_STUDIES = [
    {
        "title": "Sensor Roll-Up Canvas",
        "result": "Unified 12M+ readings into curiosity cards for field teams.",
        "details": "Auto-clustered anomalies and piped highlights into a real-time wall.",
    },
    {
        "title": "Support Inbox Storyboard",
        "result": "Let ops skim conversation themes in under a minute.",
        "details": "Mixed embeddings with visual prompts to humanize the metrics.",
    },
    {
        "title": "Community Data Playground",
        "result": "Grew participation 3x by letting everyone remix city datasets.",
        "details": "Embedded drag-and-drop explorers inside a civic hack night site.",
    },
]

TOOLKIT = {
    "core": ["Python", "SQL", "TypeScript", "Figma", "Bash"],
    "analytics": ["Time-series", "Segmentation", "Explainable ML"],
    "platforms": ["DuckDB", "Snowflake", "BigQuery", "Power BI", "Superset"],
}

SIGNAL_BOARD = {
    "Signal Drift": [
        {"period": "2022 Q1", "value": 42},
        {"period": "2022 Q2", "value": 38},
        {"period": "2022 Q3", "value": 44},
        {"period": "2022 Q4", "value": 51},
        {"period": "2023 Q1", "value": 57},
        {"period": "2023 Q2", "value": 49},
        {"period": "2023 Q3", "value": 53},
        {"period": "2023 Q4", "value": 61},
        {"period": "2024 Q1", "value": 66},
        {"period": "2024 Q2", "value": 69},
    ],
    "Freshness Score": [
        {"period": "2022 Q1", "value": 68},
        {"period": "2022 Q2", "value": 71},
        {"period": "2022 Q3", "value": 64},
        {"period": "2022 Q4", "value": 73},
        {"period": "2023 Q1", "value": 79},
        {"period": "2023 Q2", "value": 74},
        {"period": "2023 Q3", "value": 81},
        {"period": "2023 Q4", "value": 84},
        {"period": "2024 Q1", "value": 87},
        {"period": "2024 Q2", "value": 90},
    ],
    "Anomaly Temperature": [
        {"period": "2022 Q1", "value": 22},
        {"period": "2022 Q2", "value": 31},
        {"period": "2022 Q3", "value": 28},
        {"period": "2022 Q4", "value": 36},
        {"period": "2023 Q1", "value": 41},
        {"period": "2023 Q2", "value": 33},
        {"period": "2023 Q3", "value": 29},
        {"period": "2023 Q4", "value": 37},
        {"period": "2024 Q1", "value": 45},
        {"period": "2024 Q2", "value": 48},
    ],
}

def _save_upload():
    if 'file' not in request.files:
        return None, "No file part detected."
    file = request.files['file']
    if file.filename == '':
        return None, "You did not select a file."
    if not file.filename.endswith('.csv'):
        return None, "Please upload a .csv file."

    filename = file.filename
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    base, ext = os.path.splitext(filename)
    safe_name = f"{base}_{timestamp}{ext}"
    filepath = os.path.join(app.config['UPLOAD_FOLDER'], safe_name)
    file.save(filepath)
    return safe_name, None


@app.route('/', methods=['GET', 'POST'])
def home():
    upload_error = None
    if request.method == 'POST':
        filename, upload_error = _save_upload()
        if filename:
            return redirect(url_for('explorer_page', filename=filename))

    return render_template(
        'index.html',
        profile=PROFILE,
        metrics=IMPACT_METRICS,
        pillars=VALUE_PILLARS,
        cases=CASE_STUDIES,
        toolkit=TOOLKIT,
        signal_keys=list(SIGNAL_BOARD.keys()),
        upload_error=upload_error,
    )


@app.route('/api/signal-wall')
def signal_wall():
    return jsonify(SIGNAL_BOARD)

@app.route('/explorer/<filename>', methods=['GET', 'POST'])
def explorer_page(filename):
    filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
    try:
        df = pd.read_csv(filepath)
        columns = df.columns.tolist()
    except Exception as e:
        return f"Error reading CSV file: {e}"

    plot_div = None
    if request.method == 'POST':
        x_axis = request.form.get('x_axis')
        y_axis = request.form.get('y_axis')
        chart_type = request.form.get('chart_type')
        plot_df = df.copy()

        is_date_axis = any(keyword in x_axis.lower() for keyword in ['date', 'time'])
        if is_date_axis:
            plot_df[x_axis] = pd.to_datetime(plot_df[x_axis], errors='coerce')
            plot_df[y_axis] = pd.to_numeric(plot_df[y_axis], errors='coerce')
        elif chart_type in ['scatter', 'line']:
            plot_df[x_axis] = pd.to_numeric(plot_df[x_axis], errors='coerce')
            plot_df[y_axis] = pd.to_numeric(plot_df[y_axis], errors='coerce')

        plot_df.dropna(subset=[x_axis, y_axis], inplace=True)

        if not plot_df.empty:
            if chart_type == 'line' and is_date_axis:
                plot_df = plot_df.sort_values(by=x_axis)
            if chart_type == 'scatter':
                fig = px.scatter(plot_df, x=x_axis, y=y_axis, title=f'{y_axis} vs. {x_axis}')
            elif chart_type == 'bar':
                fig = px.bar(plot_df, x=x_axis, y=y_axis, title=f'{y_axis} by {x_axis}')
            else:
                fig = px.line(plot_df, x=x_axis, y=y_axis, title=f'{y_axis} over {x_axis}')
            
            plot_div = fig.to_html(full_html=False)

    table_html = df.head(10).to_html(classes='data-table', border=0)

    numeric_cols = df.select_dtypes(include='number')
    insight_cards = []
    if not df.empty:
        insight_cards.append({
            "label": "Observations",
            "value": f"{len(df):,}",
            "hint": "rows processed",
        })
        insight_cards.append({
            "label": "Columns",
            "value": f"{len(df.columns)}",
            "hint": "features available",
        })
        missing_ratio = (df.isna().sum().sum() / (len(df) * len(df.columns))) * 100 if len(df.columns) else 0
        insight_cards.append({
            "label": "Missing Data",
            "value": f"{missing_ratio:.1f}%",
            "hint": "overall null share",
        })
        if not numeric_cols.empty:
            insight_cards.append({
                "label": "Numeric Fields",
                "value": f"{len(numeric_cols.columns)}",
                "hint": "eligible for charts",
            })
    
    return render_template(
        'explorer.html',
        columns=columns,
        plot_div=plot_div,
        table_html=table_html,
        filename=filename,
        insights=insight_cards,
    )

if __name__ == '__main__':
    app.run(debug=True)
