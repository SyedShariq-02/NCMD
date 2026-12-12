import * as api from './api.js';

let activeDatasetId = null;
let activeItem = null;
let currentImage = null;
let annotations = [];
let mode = 'bbox';
let dragStart = null;
let dragCurrent = null;
let polygonPoints = [];

function getCanvasAndCtx() {
    const canvas = document.getElementById('annotationCanvas');
    return { canvas, ctx: canvas.getContext('2d') };
}

function redraw() {
    const { canvas, ctx } = getCanvasAndCtx();
    ctx.clearRect(0, 0, canvas.width, canvas.height);

    if (currentImage) {
        ctx.drawImage(currentImage, 0, 0, canvas.width, canvas.height);
    } else {
        ctx.fillStyle = '#0d1729';
        ctx.fillRect(0, 0, canvas.width, canvas.height);
    }

    annotations.forEach((ann) => {
        let coords = {};
        try {
            coords = JSON.parse(ann.coordinates_json || '{}');
        } catch {
            coords = {};
        }
        ctx.strokeStyle = '#4f8cff';
        ctx.lineWidth = 2;
        ctx.fillStyle = 'rgba(79, 140, 255, 0.18)';

        if (ann.geometry_type === 'polygon' && Array.isArray(coords.points) && coords.points.length >= 3) {
            ctx.beginPath();
            coords.points.forEach((pt, idx) => {
                if (idx === 0) ctx.moveTo(pt.x, pt.y);
                else ctx.lineTo(pt.x, pt.y);
            });
            ctx.closePath();
            ctx.fill();
            ctx.stroke();
            ctx.fillStyle = '#9dc2ff';
            ctx.fillText(ann.label, coords.points[0].x + 4, Math.max(14, coords.points[0].y - 4));
        } else if (coords.width && coords.height) {
            ctx.fillRect(coords.x, coords.y, coords.width, coords.height);
            ctx.strokeRect(coords.x, coords.y, coords.width, coords.height);
            ctx.fillStyle = '#9dc2ff';
            ctx.fillText(ann.label, coords.x + 4, Math.max(14, coords.y - 4));
        }
    });

    if (mode === 'bbox' && dragStart && dragCurrent) {
        const x = Math.min(dragStart.x, dragCurrent.x);
        const y = Math.min(dragStart.y, dragCurrent.y);
        const w = Math.abs(dragCurrent.x - dragStart.x);
        const h = Math.abs(dragCurrent.y - dragStart.y);
        ctx.strokeStyle = '#22c55e';
        ctx.lineWidth = 2;
        ctx.strokeRect(x, y, w, h);
    }

    if (mode === 'polygon' && polygonPoints.length) {
        ctx.strokeStyle = '#f59e0b';
        ctx.lineWidth = 2;
        ctx.beginPath();
        polygonPoints.forEach((pt, idx) => {
            if (idx === 0) ctx.moveTo(pt.x, pt.y);
            else ctx.lineTo(pt.x, pt.y);
        });
        ctx.stroke();
    }
}

function renderAnnotationList() {
    const container = document.getElementById('annotationList');
    if (!annotations.length) {
        container.innerHTML = '<div class="muted">No annotations yet. Draw on the canvas!</div>';
        return;
    }
    container.innerHTML = annotations
        .map(
            (ann) => `
        <div style="display:flex;justify-content:space-between;align-items:center;padding:6px 0;border-bottom:1px solid rgba(255,255,255,0.08);">
            <span><span class="pill">${ann.label}</span> <span class="muted">${ann.geometry_type}</span></span>
            <button type="button" class="btn-secondary" data-delete-ann="${ann.id}">Delete</button>
        </div>
    `,
        )
        .join('');
}

async function refreshAnnotations() {
    if (!activeDatasetId || !activeItem) return;
    const { ok, data } = await api.fetchAnnotations(activeDatasetId, activeItem.id);
    annotations = ok && Array.isArray(data) ? data : [];
    renderAnnotationList();
    redraw();
}

export async function openAnnotator(datasetId, item) {
    activeDatasetId = datasetId;
    activeItem = item;
    polygonPoints = [];
    dragStart = null;
    dragCurrent = null;

    const panel = document.getElementById('annotatorPanel');
    panel.classList.remove('hidden');
    document.getElementById('annotatorTitle').textContent = `Annotation Studio — ${item.filename}`;
    document.getElementById('annotationStatus').textContent = 'Drag to draw a bounding box or switch to Polygon mode.';

    const { canvas } = getCanvasAndCtx();
    const blobUrl = await api.fetchDatasetItemBlobUrl(datasetId, item.id);
    if (blobUrl) {
        const img = new Image();
        img.onload = () => {
            currentImage = img;
            canvas.width = Math.min(Math.max(img.width, 320), 800);
            canvas.height = Math.round((canvas.width / Math.max(img.width, 1)) * img.height);
            redraw();
        };
        img.src = blobUrl;
    } else {
        currentImage = null;
        redraw();
    }

    await refreshAnnotations();
}

function canvasPoint(event) {
    const { canvas } = getCanvasAndCtx();
    const rect = canvas.getBoundingClientRect();
    return {
        x: Math.round(((event.clientX - rect.left) / rect.width) * canvas.width),
        y: Math.round(((event.clientY - rect.top) / rect.height) * canvas.height),
    };
}

export function initAnnotator() {
    const { canvas } = getCanvasAndCtx();
    const modeSelect = document.getElementById('annotationModeSelect');
    const finishPolyBtn = document.getElementById('finishPolygonBtn');

    modeSelect.addEventListener('change', () => {
        mode = modeSelect.value;
        polygonPoints = [];
        finishPolyBtn.classList.toggle('hidden', mode !== 'polygon');
        redraw();
    });

    document.getElementById('clearPendingDrawBtn').addEventListener('click', () => {
        polygonPoints = [];
        dragStart = null;
        dragCurrent = null;
        redraw();
    });

    finishPolyBtn.addEventListener('click', async () => {
        if (!activeDatasetId || !activeItem || polygonPoints.length < 3) return;
        const label = document.getElementById('annotationLabelInput').value.trim() || 'object';
        const { ok } = await api.createAnnotation(activeDatasetId, {
            item_id: activeItem.id,
            label,
            geometry_type: 'polygon',
            coordinates_json: JSON.stringify({ points: polygonPoints }),
        });
        polygonPoints = [];
        if (ok) {
            document.getElementById('annotationStatus').textContent = `Saved polygon "${label}".`;
            await refreshAnnotations();
        }
    });

    canvas.addEventListener('mousedown', (event) => {
        if (!activeDatasetId || !activeItem) return;
        const pt = canvasPoint(event);
        if (mode === 'polygon') {
            polygonPoints.push(pt);
            redraw();
        } else {
            dragStart = pt;
            dragCurrent = pt;
        }
    });

    canvas.addEventListener('mousemove', (event) => {
        if (mode !== 'bbox' || !dragStart) return;
        dragCurrent = canvasPoint(event);
        redraw();
    });

    canvas.addEventListener('mouseup', async () => {
        if (mode !== 'bbox' || !dragStart || !dragCurrent) return;
        const x = Math.min(dragStart.x, dragCurrent.x);
        const y = Math.min(dragStart.y, dragCurrent.y);
        const width = Math.abs(dragCurrent.x - dragStart.x);
        const height = Math.abs(dragCurrent.y - dragStart.y);
        dragStart = null;
        dragCurrent = null;
        if (width < 4 || height < 4) {
            redraw();
            return;
        }
        const label = document.getElementById('annotationLabelInput').value.trim() || 'object';
        const { ok } = await api.createAnnotation(activeDatasetId, {
            item_id: activeItem.id,
            label,
            geometry_type: 'bbox',
            coordinates_json: JSON.stringify({ x, y, width, height }),
        });
        if (ok) {
            document.getElementById('annotationStatus').textContent = `Saved bbox "${label}".`;
            await refreshAnnotations();
        }
    });

    document.getElementById('annotationList').addEventListener('click', async (event) => {
        const annId = event.target.getAttribute('data-delete-ann');
        if (!annId) return;
        const { ok } = await api.deleteAnnotation(annId);
        if (ok) {
            document.getElementById('annotationStatus').textContent = `Deleted annotation #${annId}.`;
            await refreshAnnotations();
        }
    });

    window.addEventListener('keydown', (event) => {
        if (document.activeElement && ['INPUT', 'TEXTAREA', 'SELECT'].includes(document.activeElement.tagName)) {
            return;
        }
        if (event.key.toLowerCase() === 'b') {
            modeSelect.value = 'bbox';
            modeSelect.dispatchEvent(new Event('change'));
        } else if (event.key.toLowerCase() === 'p') {
            modeSelect.value = 'polygon';
            modeSelect.dispatchEvent(new Event('change'));
        }
    });
}
