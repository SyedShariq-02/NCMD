import * as api from './api.js';

let currentDatasetId = null;
let currentViewMode = 'grid';
let cachedItems = [];
let onSelectItemCallback = null;

export function setOnSelectItem(fn) {
    onSelectItemCallback = fn;
}

export function getActiveDatasetId() {
    return currentDatasetId;
}

export async function loadExplorer(datasetId) {
    currentDatasetId = datasetId;
    const panel = document.getElementById('explorerPanel');
    if (!datasetId) {
        panel.classList.add('hidden');
        return;
    }
    panel.classList.remove('hidden');
    document.getElementById('explorerTitle').textContent = `Dataset Explorer (#${datasetId})`;

    const split = document.getElementById('explorerSplitFilter').value;
    const search = document.getElementById('explorerSearch').value.trim();
    const { ok, data } = await api.fetchDatasetItems(datasetId, { split, search });
    cachedItems = ok && Array.isArray(data) ? data : [];
    renderExplorerItems(cachedItems);
}

function renderExplorerItems(items) {
    const container = document.getElementById('explorerItems');
    if (!items.length) {
        container.innerHTML = '<div class="muted">No matching items in this dataset.</div>';
        return;
    }

    if (currentViewMode === 'list') {
        const rows = items
            .map(
                (it) => `
            <tr data-item-id="${it.id}" class="clickable-row">
                <td>${it.filename}</td>
                <td>${it.width ? `${it.width}x${it.height}` : '—'}</td>
                <td><span class="pill">${it.split}</span></td>
                <td>${it.label_hint || '—'}</td>
                <td><button type="button" class="btn-secondary" data-annotate-item="${it.id}">Annotate</button></td>
            </tr>
        `,
            )
            .join('');
        container.innerHTML = `<table><thead><tr><th>File</th><th>Dimensions</th><th>Split</th><th>Label Hint</th><th>Action</th></tr></thead><tbody>${rows}</tbody></table>`;
        return;
    }

    container.innerHTML = `<div class="explorer-grid">${items
        .map(
            (it) => `
        <div class="explorer-card" data-item-id="${it.id}">
            <div class="explorer-thumb" id="thumb-${it.id}">
                <span class="muted">Loading...</span>
            </div>
            <div class="explorer-meta">
                <strong>${it.filename}</strong>
                <div class="muted">${it.width ? `${it.width}x${it.height}` : 'Binary'} · ${it.split}</div>
                <button type="button" class="btn-secondary" data-annotate-item="${it.id}">Annotate</button>
            </div>
        </div>
    `,
        )
        .join('')}</div>`;

    items.forEach(async (it) => {
        const thumb = document.getElementById(`thumb-${it.id}`);
        if (!thumb) return;
        const blobUrl = await api.fetchDatasetItemBlobUrl(currentDatasetId, it.id);
        if (blobUrl) {
            thumb.innerHTML = `<img src="${blobUrl}" alt="${it.filename}" />`;
        } else {
            thumb.innerHTML = '<span class="muted">No preview</span>';
        }
    });
}

function renderInspector(item) {
    const inspector = document.getElementById('explorerInspector');
    if (!item) {
        inspector.innerHTML = '<div class="muted">Select an item to inspect metadata.</div>';
        return;
    }
    inspector.innerHTML = `
        <h4>${item.filename}</h4>
        <div class="muted">ID: #${item.id}</div>
        <div class="muted">Split: ${item.split}</div>
        <div class="muted">Size: ${item.size_bytes} bytes</div>
        <div class="muted">Dimensions: ${item.width ? `${item.width}x${item.height}` : 'N/A'}</div>
        <div class="muted">Label Hint: ${item.label_hint || 'None'}</div>
        <div class="muted" style="word-break:break-all;">SHA-256: ${item.sha256 || 'N/A'}</div>
    `;
}

export function initExplorer() {
    document.getElementById('explorerSearch').addEventListener('input', () => {
        if (currentDatasetId) loadExplorer(currentDatasetId);
    });
    document.getElementById('explorerSplitFilter').addEventListener('change', () => {
        if (currentDatasetId) loadExplorer(currentDatasetId);
    });
    document.getElementById('explorerViewToggle').addEventListener('click', () => {
        currentViewMode = currentViewMode === 'grid' ? 'list' : 'grid';
        document.getElementById('explorerViewToggle').textContent =
            currentViewMode === 'grid' ? 'Switch to List' : 'Switch to Grid';
        renderExplorerItems(cachedItems);
    });
    document.getElementById('explorerItems').addEventListener('click', (event) => {
        const annotateId = event.target.getAttribute('data-annotate-item');
        const card = event.target.closest('[data-item-id]');
        const itemId = Number(annotateId || (card && card.getAttribute('data-item-id')));
        if (!itemId) return;
        const item = cachedItems.find((it) => it.id === itemId);
        renderInspector(item);
        if (annotateId && item && onSelectItemCallback) {
            onSelectItemCallback(currentDatasetId, item);
        }
    });
}
