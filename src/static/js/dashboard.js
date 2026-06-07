const MAX = 300;

const history = JSON.parse(document.getElementById('history-data').textContent);

// ── Chart ──────────────────────────────────────────────────────────────────
const ctx = document.getElementById('tempChart').getContext('2d');
const chart = new Chart(ctx, {
    type: 'line',
    data: {
        labels: history.map(r => r.t),
        datasets: [
            { label: 'CPU',  data: history.map(r => r.cpu), borderColor: '#ef4444', backgroundColor: 'rgba(239,68,68,0.07)',  borderWidth: 2, tension: 0.3, pointRadius: 0, fill: true },
            { label: 'GPU',  data: history.map(r => r.gpu), borderColor: '#3b82f6', backgroundColor: 'rgba(59,130,246,0.07)', borderWidth: 2, tension: 0.3, pointRadius: 0, fill: true },
            { label: 'M.2',  data: history.map(r => r.m2),  borderColor: '#22c55e', backgroundColor: 'rgba(34,197,94,0.07)',  borderWidth: 2, tension: 0.3, pointRadius: 0, fill: true },
        ],
    },
    options: {
        responsive: true,
        maintainAspectRatio: false,
        animation: false,
        interaction: { intersect: false, mode: 'index' },
        scales: {
            x: {
                ticks: { maxTicksLimit: 8, color: '#6b7280', font: { family: 'monospace' } },
                grid: { color: 'rgba(255,255,255,0.04)' },
                border: { color: 'rgba(255,255,255,0.08)' },
            },
            y: {
                min: 20,
                suggestedMax: 90,
                ticks: { callback: v => v + '°C', color: '#6b7280', font: { family: 'monospace' } },
                grid: { color: 'rgba(255,255,255,0.04)' },
                border: { color: 'rgba(255,255,255,0.08)' },
            },
        },
        plugins: {
            legend: { labels: { color: '#9ca3af', usePointStyle: true, pointStyleWidth: 10, font: { size: 12 } } },
            tooltip: {
                backgroundColor: 'rgba(17,24,39,0.95)',
                borderColor: 'rgba(255,255,255,0.08)',
                borderWidth: 1,
                titleColor: '#d1d5db',
                bodyColor: '#9ca3af',
                callbacks: { label: c => ` ${c.dataset.label}: ${c.parsed.y?.toFixed(1) ?? '—'}°C` },
            },
        },
    },
});

// ── Stat cards ─────────────────────────────────────────────────────────────
const cpuEl    = document.getElementById('cpu-val');
const gpuEl    = document.getElementById('gpu-val');
const m2El     = document.getElementById('m2-val');
const statusEl = document.getElementById('status');

function tempClass(t) {
    if (t == null) return 'text-gray-500';
    if (t < 50)   return 'text-green-400';
    if (t < 70)   return 'text-yellow-400';
    if (t < 80)   return 'text-orange-400';
    return 'text-red-500';
}

function updateCards(r) {
    [[cpuEl, r.cpu], [gpuEl, r.gpu], [m2El, r.m2]].forEach(([el, val]) => {
        el.textContent = val != null ? val.toFixed(1) + '°C' : '—';
        el.className = 'text-4xl font-mono font-bold ' + tempClass(val);
    });
}

function pushReading(r) {
    chart.data.labels.push(r.t);
    chart.data.datasets[0].data.push(r.cpu);
    chart.data.datasets[1].data.push(r.gpu);
    chart.data.datasets[2].data.push(r.m2);
    if (chart.data.labels.length > MAX) {
        chart.data.labels.shift();
        chart.data.datasets.forEach(ds => ds.data.shift());
    }
    chart.update('none');
}

if (history.length > 0) updateCards(history.at(-1));

// ── Benchmarks ─────────────────────────────────────────────────────────────
const benchBtns  = document.querySelectorAll('.bench-btn');
const benchLog   = document.getElementById('bench-log');
const benchStatus = document.getElementById('bench-status');

function setBenchRunning(name) {
    benchBtns.forEach(b => b.disabled = true);
    benchBtns.forEach(b => b.classList.add('opacity-40', 'cursor-not-allowed'));
    benchStatus.textContent = `Running: ${name}…`;
    benchStatus.className = 'text-xs text-yellow-400';
    benchLog.textContent = '';
}

function setBenchIdle() {
    benchBtns.forEach(b => b.disabled = false);
    benchBtns.forEach(b => b.classList.remove('opacity-40', 'cursor-not-allowed'));
    benchStatus.textContent = 'Idle';
    benchStatus.className = 'text-xs text-gray-500';
}

function appendLog(line) {
    benchLog.textContent += line + '\n';
    benchLog.scrollTop = benchLog.scrollHeight;
}

benchBtns.forEach(btn => {
    btn.addEventListener('click', async () => {
        const name = btn.dataset.bench;
        const res = await fetch(`/benchmark/${name}`, { method: 'POST' });
        if (!res.ok) {
            const err = await res.json();
            appendLog(`[error] ${err.error}`);
        }
    });
});

// ── WebSocket ──────────────────────────────────────────────────────────────
const proto = location.protocol === 'https:' ? 'wss:' : 'ws:';
const ws = new WebSocket(`${proto}//${location.host}/ws`);

ws.onopen = () => {
    statusEl.textContent = '● Live';
    statusEl.className = 'text-green-400 text-sm';
};

ws.onclose = () => {
    statusEl.textContent = '○ Disconnected';
    statusEl.className = 'text-red-400 text-sm';
};

ws.onmessage = ({ data }) => {
    const msg = JSON.parse(data);
    if (msg.type === 'history') {
        chart.data.labels = msg.data.map(r => r.t);
        chart.data.datasets[0].data = msg.data.map(r => r.cpu);
        chart.data.datasets[1].data = msg.data.map(r => r.gpu);
        chart.data.datasets[2].data = msg.data.map(r => r.m2);
        chart.update('none');
        if (msg.data.length > 0) updateCards(msg.data.at(-1));
    } else if (msg.type === 'reading') {
        updateCards(msg);
        pushReading(msg);
    } else if (msg.type === 'benchmark_start') {
        setBenchRunning(msg.name);
    } else if (msg.type === 'benchmark_log') {
        appendLog(msg.line);
    } else if (msg.type === 'benchmark_done') {
        setBenchIdle();
    }
};
