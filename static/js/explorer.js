document.addEventListener('DOMContentLoaded', () => {
    const tabButtons = document.querySelectorAll('.tab-btn[data-tab]');
    const tabPanels = document.querySelectorAll('.tab-panel[data-panel]');

    function activateTab(tabName) {
        tabButtons.forEach((btn) => {
            const active = btn.dataset.tab === tabName;
            btn.classList.toggle('active', active);
            btn.setAttribute('aria-selected', String(active));
        });
        tabPanels.forEach((panel) => {
            panel.classList.toggle('active', panel.dataset.panel === tabName);
        });
        // Trigger Plotly resize so hidden-tab charts render at full container width.
        window.dispatchEvent(new Event('resize'));
    }

    tabButtons.forEach((btn) => {
        btn.addEventListener('click', () => activateTab(btn.dataset.tab));
    });

    const chartTypeSelect = document.getElementById('chart_type');
    const yGroup = document.getElementById('y-group');
    const aggGroup = document.getElementById('agg-group');
    const colorGroup = document.getElementById('color-group');

    function syncControlVisibility() {
        if (!chartTypeSelect) {
            return;
        }
        const type = chartTypeSelect.value;
        if (yGroup) {
            yGroup.style.display = type === 'histogram' || type === 'heatmap' ? 'none' : 'grid';
        }
        if (aggGroup) {
            aggGroup.style.display = type === 'bar' ? 'grid' : 'none';
        }
        if (colorGroup) {
            colorGroup.style.display =
                type === 'heatmap' || type === 'bar' || type === 'line' ? 'none' : 'grid';
        }
    }

    if (chartTypeSelect) {
        chartTypeSelect.addEventListener('change', syncControlVisibility);
        syncControlVisibility();
    }
});
