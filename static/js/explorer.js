document.addEventListener('DOMContentLoaded', () => {
    const selects = document.querySelectorAll('.control-select');
    const form = document.querySelector('.control-form');
    if (!form || selects.length === 0) {
        return;
    }

    const summary = document.createElement('p');
    summary.className = 'control-summary';
    form.appendChild(summary);

    function updateSummary() {
        const x = document.getElementById('x_axis');
        const y = document.getElementById('y_axis');
        const chartType = document.getElementById('chart_type');
        summary.textContent = `Plotting ${y?.value || 'Y'} vs ${x?.value || 'X'} as a ${chartType?.value || 'line'} chart.`;
    }

    selects.forEach(select => select.addEventListener('change', updateSummary));
    updateSummary();
});
