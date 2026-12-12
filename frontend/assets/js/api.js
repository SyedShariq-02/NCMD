import { state } from './state.js';

const apiBase = window.location.origin.startsWith('http')
    ? `${window.location.origin}/api/v1`
    : 'http://127.0.0.1:8000/api/v1';

export function authHeaders(addJson = true) {
    const headers = {};
    if (state.accessToken) {
        headers.Authorization = `Bearer ${state.accessToken}`;
    }
    if (addJson) {
        headers['Content-Type'] = 'application/json';
    }
    return headers;
}

export async function login(email, password) {
    const response = await fetch(`${apiBase}/auth/login`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ email, password }),
    });
    return { ok: response.ok, data: await response.json() };
}

export async function fetchDashboard() {
    const response = await fetch(`${apiBase}/dashboard`, {
        headers: authHeaders(false),
    });
    return { ok: response.ok, data: await response.json() };
}

export async function createProject(name, description) {
    const response = await fetch(`${apiBase}/projects`, {
        method: 'POST',
        headers: authHeaders(),
        body: JSON.stringify({ name, description }),
    });
    return { ok: response.ok, data: await response.json() };
}

export async function fetchProjectDatasets(projectId) {
    const response = await fetch(`${apiBase}/projects/${projectId}/datasets`, {
        headers: authHeaders(false),
    });
    return { ok: response.ok, data: await response.json() };
}

export async function uploadDatasetFiles(projectId, files) {
    const formData = new FormData();
    Array.from(files).forEach((file) => formData.append('files', file));
    const response = await fetch(`${apiBase}/projects/${projectId}/datasets/upload`, {
        method: 'POST',
        headers: authHeaders(false),
        body: formData,
    });
    return { ok: response.ok, data: await response.json() };
}

export async function createTrainingRun(projectId, payload) {
    const response = await fetch(`${apiBase}/projects/${projectId}/training-runs`, {
        method: 'POST',
        headers: authHeaders(),
        body: JSON.stringify(payload),
    });
    return { ok: response.ok, data: await response.json() };
}

export async function submitEvaluation(projectId, payload) {
    const response = await fetch(`${apiBase}/projects/${projectId}/evaluation`, {
        method: 'POST',
        headers: authHeaders(),
        body: JSON.stringify(payload),
    });
    return { ok: response.ok, data: await response.json() };
}

export async function createDeployment(projectId, payload) {
    const response = await fetch(`${apiBase}/projects/${projectId}/deployments`, {
        method: 'POST',
        headers: authHeaders(),
        body: JSON.stringify(payload),
    });
    return { ok: response.ok, data: await response.json() };
}
