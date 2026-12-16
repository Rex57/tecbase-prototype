import { AccountJournalDashboardGraphField } from "@account/views/account_journal_dashboard_graph/account_journal_dashboard_graph_field";
import { patch } from "@web/core/utils/patch";

// The graph of a journal's card in the prototype's form (run 8 D8; app-overview.css .ov-bars, .ov-line): Odoo's data, with the colours of
// its place on the page (tecbase_theme, records.scss), so that Light and Dark need nothing here.
function look(canvas) {
    const style = getComputedStyle(canvas);
    return {
        color: style.color,
        area: style.getPropertyValue("--tecbase-graph-area"),
        ground: style.getPropertyValue("--tecbase-graph-ground"),
        ticks: { color: style.getPropertyValue("--tecbase-graph-label"), font: { family: style.fontFamily, size: 10.5 }, maxRotation: 0, padding: 0 },
    };
}

patch(AccountJournalDashboardGraphField.prototype, {
    getMonthlyTotalChartConfig() {
        const config = super.getMonthlyTotalChartConfig();
        const { color, ticks } = look(this.chart.ref());
        Object.assign(config.data.datasets[0], { backgroundColor: color, borderRadius: 4, categoryPercentage: 1, barPercentage: 0.7, maxBarThickness: 30 });
        Object.assign(config.options.scales.x, { ticks, border: { display: false } });
        config.options.scales.y.max = Math.max(0, ...this.data[0].values) || undefined; // the highest bar has the full height
        return config;
    },
    getLineChartConfig() {
        const config = super.getLineChartConfig();
        const { color, area, ground, ticks } = look(this.chart.ref());
        const last = this.data[0].values.length - 1;
        Object.assign(config.data.datasets[0], {
            borderColor: color, backgroundColor: area, cubicInterpolationMode: "default", borderJoinStyle: "round", clip: false,
            // A dot on the latest value only.
            pointRadius: ({ index }) => (index === last ? 5 : 0), pointBackgroundColor: color, pointBorderColor: ground, pointBorderWidth: 2,
            hoverBackgroundColor: color, pointHoverBorderColor: ground,
        });
        config.options.layout.padding = { top: 6, right: 5 };
        config.options.plugins.tooltip.callbacks.labelColor = () => ({ backgroundColor: color });
        config.options.scales.x = {
            grid: { display: false },
            border: { display: false },
            ticks: { ...ticks, autoSkip: false, align: "inner", callback: (value, index) => (index === 0 || index === last ? config.data.labels[index] : "") },
        };
        return config;
    },
});
