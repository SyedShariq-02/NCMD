import * as api from './api.js';

let selectedRunId = null;

function buildSparklineSvg(points, color, label) {
    if (!points.length) {
        return `<div class="muted">No ${label} points yet.</div>`;
    }
    const w = 320;
    const h = 110;
    const maxVal = Math.max(...points, 1);
    const minVal = Math.min(...points, 0);
    const span = Math.max(maxVal - minVal, 0.001);
    const coords = points
        .map((v, idx) => {
            const x = points.length === 1 ? w / 2 : (idx / (points.length - 1)) * (w - 20) + 10;
            const y = h - 14 - ((v - minVal) / span) * (h - 28);
            return `${x.toFixed(1)},${y.toFixed(1)}`;
        })
        .join(' ');
    return `
        <div class="muted" style="margin-bottom:4px;">${label} (latest: ${points[points.length - 1].toFixed(4)})</div>
        <svg viewBox="0 0 ${w} ${h}" width="100%" height="${h}" style="background:#08101e;border-radius:10px;">
            <polyline fill="none" stroke="${color}" stroke-width="2.5" points="${coords}" />
        </svg>
    `;
}

export async function refreshTrainingMonitor(runId = selectedRunId) {
    const { ok, data: runs } = await api.fetchTrainingRuns();
    if (!ok || !Array.isArray(runs)) return;

    const select = document.getElementById('monitorRunSelect');
    select.innerHTML =
        '<option value="">Select training run</option>' +
        runs
            .map(
                (r) =>
                    `<option value="${r.id}">#${r.id} ${r.name} (${r.model} · ${r.status})</option>`,
            )
            .join('');

    if (runId && runs.some((r) => String(r.id) === String(runId))) {
        selectedRunId = Number(runId);
        select.value = String(selectedRunId);
    } else if (!selectedRunId && runs.length) {
        selectedRunId = runs[runs.length - 1].id;
        select.value = String(selectedRunId);
    }

    if (!selectedRunId) return;
    const [metricsRes, logsRes] = await Promise.all([
        api.fetchTrainingMetrics(selectedRunId),
        api.fetchTrainingLogs(selectedRunId),
    ]);

    const metrics = metricsRes.ok && Array.isArray(metricsRes.data) ? metricsRes.data : [];
    const logs = logsRes.ok && Array.isArray(logsRes.data) ? logsRes.data : [];

    document.getElementById('lossChartContainer').innerHTML = buildSparklineSvg(
        metrics.map((m) => m.loss),
        '#f59e0b',
        'Training Loss',
    );
    document.getElementById('accChartContainer').innerHTML = buildSparklineSvg(
        metrics.map((m) => m.accuracy),
        '#22c55e',
        'Accuracy',
    );

    const logBox = document.getElementById('trainingLogTerminal');
    logBox.textContent = logs.length
        ? logs.map((l) => `[${l.level}] ${l.message}`).join('\n')
        : 'No logs recorded for this run yet.';
}

export function initTrainingMonitor() {
    document.getElementById('monitorRunSelect').addEventListener('change', (event) => {
        selectedRunId = event.target.value ? Number(event.target.value) : null;
        refreshTrainingMonitor(selectedRunId);
    });
    document.getElementById('refreshMonitorBtn').addEventListener('click', () => {
        refreshTrainingMonitor(selectedRunId);
    });
    ['pause', 'resume', 'stop'].forEach((action) => {
        document.getElementById(`runControl_${action}`).addEventListener('click', async () => {
            if (!selectedRunId) return;
            const { ok, data } = await api.controlTrainingRun(selectedRunId, action);
            document.getElementById('monitorStatus').textContent = ok
                ? `Run #${selectedRunId} status: ${data.status}`
                : api.extractErrorMessage(data, `Could not ${action} run.`);
            await refreshTrainingMonitor(selectedRunId);
        });
    });
}
