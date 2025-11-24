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
    "tagline": "Economics & Finance Data Strategist",
    "location": "Mumbai, India",
    "availability": "Open to macro research, investment strategy, and FinTech analytics roles",
    "headline": (
        "I translate messy macroeconomic signals into crisp narratives, actionable forecasts,"
        " and investable ideas."
    ),
}

IMPACT_METRICS = [
    {"label": "Capital Impact", "value": "$3.2B", "context": "Assets influenced by analytics"},
    {"label": "Research Velocity", "value": "140 hrs", "context": "Saved per quarter via automation"},
    {"label": "Signal Accuracy", "value": "93%", "context": "Directional hit-rate vs. benchmarks"},
    {"label": "Policy Coverage", "value": "17", "context": "Economies monitored in real time"},
]

VALUE_PILLARS = [
    {
        "title": "Macro Strategy",
        "copy": "Scenario design + stress testing for central banks, sovereign wealth funds, and global AMs.",
    },
    {
        "title": "Financial Modeling",
        "copy": "Bottom-up models linked to macro drivers, panel regressions, and portfolio sensitivities.",
    },
    {
        "title": "Risk Intelligence",
        "copy": "Intraday alerting pipelines, liquidity heatmaps, and ESG-adjusted risk dashboards.",
    },
]

CASE_STUDIES = [
    {
        "title": "Sovereign Liquidity Early-Warning System",
        "result": "Cut false alarms by 57% and anticipated two downgrades three weeks early.",
        "details": "Combined BIS flows, FX options, and funding spreads into a live probability score.",
    },
    {
        "title": "Carbon-to-Credit Transmission Map",
        "result": "Unlocked $220M sustainability-linked issuance by quantifying carbon intensity deltas.",
        "details": "Mapped Scope 1 & 2 reductions to pricing spreads with a blended machine learning stack.",
    },
    {
        "title": "Inflation Nowcast Suite",
        "result": "Brought forecast error under 40 bps while compressing delivery cycles to daily.",
        "details": "Used point-of-sale data, freight indices, and text sentiment to refresh inflation outlooks.",
    },
]

TOOLKIT = {
    "core": ["Python", "SQL", "R", "dbt", "Spark"],
    "analytics": ["Time-series modeling", "Bayesian inference", "Explainable AI"],
    "platforms": ["Bloomberg", "FactSet", "Refinitiv", "Snowflake", "Power BI"],
}

MACRO_DASHBOARD = {
    "Global Growth Momentum": [
        {"period": "2022 Q1", "value": 2.5},
        {"period": "2022 Q2", "value": 2.1},
        {"period": "2022 Q3", "value": 2.3},
        {"period": "2022 Q4", "value": 2.9},
        {"period": "2023 Q1", "value": 2.7},
        {"period": "2023 Q2", "value": 2.4},
        {"period": "2023 Q3", "value": 2.6},
        {"period": "2023 Q4", "value": 2.8},
        {"period": "2024 Q1", "value": 3.1},
        {"period": "2024 Q2", "value": 3.4},
    ],
    "Inflation Pulse": [
        {"period": "2022 Q1", "value": 7.2},
        {"period": "2022 Q2", "value": 8.1},
        {"period": "2022 Q3", "value": 8.4},
        {"period": "2022 Q4", "value": 7.8},
        {"period": "2023 Q1", "value": 6.9},
        {"period": "2023 Q2", "value": 6.2},
        {"period": "2023 Q3", "value": 5.7},
        {"period": "2023 Q4", "value": 5.2},
        {"period": "2024 Q1", "value": 4.8},
        {"period": "2024 Q2", "value": 4.5},
    ],
    "Yield Curve Pressure": [
        {"period": "2022 Q1", "value": -35},
        {"period": "2022 Q2", "value": -15},
        {"period": "2022 Q3", "value": -5},
        {"period": "2022 Q4", "value": 10},
        {"period": "2023 Q1", "value": 45},
        {"period": "2023 Q2", "value": 32},
        {"period": "2023 Q3", "value": 18},
        {"period": "2023 Q4", "value": -4},
        {"period": "2024 Q1", "value": 8},
        {"period": "2024 Q2", "value": 27},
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
        macro_keys=list(MACRO_DASHBOARD.keys()),
        upload_error=upload_error,
    )


@app.route('/api/macro-dashboard')
def macro_dashboard():
    return jsonify(MACRO_DASHBOARD)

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
