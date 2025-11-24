const chartElement = document.getElementById('signal-chart');
const controlWrapper = document.querySelector('.indicator-controls[data-endpoint]');

async function fetchSignalSeries(endpoint) {
    const response = await fetch(endpoint);
    if (!response.ok) {
        throw new Error('Unable to load signal wall data.');
    }
    return response.json();
}

function renderChart(indicator, series) {
    if (!chartElement) {
        return;
    }

    const periods = series.map(point => point.period);
    const values = series.map(point => point.value);

    const data = [{
        type: 'scatter',
        mode: 'lines+markers',
        x: periods,
        y: values,
        line: {
            color: '#ffb347',
            width: 3,
            shape: 'spline'
        },
        marker: {
            color: '#c084fc',
            size: 9,
            line: {
                color: '#030617',
                width: 2
            }
        },
        hovertemplate: '%{x}<br>%{y:.2f}<extra>' + indicator + '</extra>'
    }];

    const layout = {
        margin: {l: 40, r: 20, t: 40, b: 40},
        paper_bgcolor: 'rgba(0,0,0,0)',
        plot_bgcolor: 'rgba(0,0,0,0)',
        font: {
            family: 'Space Grotesk, Inter, system-ui',
            color: '#e8ebff'
        },
        xaxis: {
            title: 'Quarter',
            ticklen: 4,
            gridcolor: 'rgba(255,255,255,0.05)',
        },
        yaxis: {
            title: indicator,
            zerolinecolor: '#1f2937',
            gridcolor: 'rgba(255,255,255,0.05)'
        },
        shapes: [
            {
                type: 'rect',
                x0: -0.5,
                x1: periods.length - 0.5,
                y0: Math.min(...values),
                y1: Math.max(...values),
                fillcolor: 'rgba(121, 167, 255, 0.08)',
                line: {width: 0}
            }
        ],
    };

    Plotly.react(chartElement, data, layout, {displayModeBar: false, responsive: true});
}

function wireIndicatorButtons(signalData) {
    if (!controlWrapper) {
        return;
    }

    const buttons = controlWrapper.querySelectorAll('button[data-indicator]');
    buttons.forEach(button => {
        button.addEventListener('click', () => {
            const indicator = button.dataset.indicator;
            const series = signalData[indicator];
            if (!series) {
                return;
            }
            buttons.forEach(btn => btn.classList.toggle('active', btn === button));
            renderChart(indicator, series);
        });
    });

    const defaultButton = Array.from(buttons).find(btn => btn.classList.contains('active')) || buttons[0];
    if (defaultButton) {
        defaultButton.click();
    }
}

(async function initDashboard() {
    if (!controlWrapper || !chartElement) {
        return;
    }

    try {
        const signalData = await fetchSignalSeries(controlWrapper.dataset.endpoint);
        wireIndicatorButtons(signalData);
    } catch (error) {
        chartElement.innerHTML = `<p class="alert">${error.message}</p>`;
        console.error(error);
    }
})();
