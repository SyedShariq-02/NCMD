import * as api from './api.js';
import { setSession, state } from './state.js';
import {
    populateProjectSelectors,
    renderAuthState,
    renderDatasetsList,
    renderProjects,
    renderSummary,
} from './ui.js';

function requireSignedIn() {
    if (!state.currentUser) {
        alert('Please sign in first');
        return false;
    }
    return true;
}

export async function loadDashboard() {
    if (!state.accessToken) {
        return;
    }
    const { ok, data } = await api.fetchDashboard();
    if (!ok) {
        return;
    }
    renderSummary(data);
    renderProjects(data.recent_projects);
    populateProjectSelectors(data.recent_projects);
}

async function loadDatasets(projectId) {
    const { ok, data } = await api.fetchProjectDatasets(projectId);
    if (ok) {
        renderDatasetsList(data);
    }
}

function bindEvents() {
    document.getElementById('refreshDashboardBtn').addEventListener('click', loadDashboard);

    document.getElementById('loginForm').addEventListener('submit', async (event) => {
        event.preventDefault();
        const email = document.getElementById('loginEmail').value;
        const password = document.getElementById('loginPassword').value;
        const { ok, data } = await api.login(email, password);
        if (ok) {
            setSession(data.user, data.access_token);
            renderAuthState(data.user);
            await loadDashboard();
        } else {
            alert(data.detail || 'Login failed');
        }
    });

    document.getElementById('projectForm').addEventListener('submit', async (event) => {
        event.preventDefault();
        if (!requireSignedIn()) return;
        const name = document.getElementById('projectName').value;
        const description = document.getElementById('projectDescription').value;
        const { ok, data } = await api.createProject(name, description);
        if (ok) {
            document.getElementById('projectForm').reset();
            await loadDashboard();
            await loadDatasets(data.id);
        }
    });

    document.getElementById('uploadForm').addEventListener('submit', async (event) => {
        event.preventDefault();
        if (!requireSignedIn()) return;
        const projectId = document.getElementById('projectSelect').value;
        const files = document.getElementById('uploadInput').files;
        if (!projectId) {
            alert('Select a project');
            return;
        }
        if (!files.length) {
            alert('Select at least one file');
            return;
        }
        const { ok, data } = await api.uploadDatasetFiles(projectId, files);
        if (ok) {
            document.getElementById('uploadStatus').textContent = `${data.uploaded_count} file(s) uploaded successfully.`;
            await loadDashboard();
            await loadDatasets(projectId);
        }
    });

    document.getElementById('trainingForm').addEventListener('submit', async (event) => {
        event.preventDefault();
        if (!requireSignedIn()) return;
        const projectId = document.getElementById('trainingProjectSelect').value;
        if (!projectId) {
            alert('Select a project');
            return;
        }
        const { ok, data } = await api.createTrainingRun(projectId, {
            name: document.getElementById('trainingName').value,
            framework: document.getElementById('trainingFramework').value,
            model: document.getElementById('trainingModel').value,
        });
        document.getElementById('trainingStatus').textContent = ok
            ? `Training run ${data.name} completed.`
            : data.detail || 'Training failed.';
        if (ok) await loadDashboard();
    });

    document.getElementById('evaluationForm').addEventListener('submit', async (event) => {
        event.preventDefault();
        if (!requireSignedIn()) return;
        const projectId = document.getElementById('evaluationProjectSelect').value;
        if (!projectId) {
            alert('Select a project');
            return;
        }
        const { ok, data } = await api.submitEvaluation(projectId, {
            metric: document.getElementById('evaluationMetric').value,
            score: parseFloat(document.getElementById('evaluationScore').value),
        });
        document.getElementById('evaluationStatus').textContent = ok
            ? `Evaluation score ${data.score} saved.`
            : data.detail || 'Evaluation submission failed.';
    });

    document.getElementById('deploymentForm').addEventListener('submit', async (event) => {
        event.preventDefault();
        if (!requireSignedIn()) return;
        const projectId = document.getElementById('deploymentProjectSelect').value;
        if (!projectId) {
            alert('Select a project');
            return;
        }
        const { ok, data } = await api.createDeployment(projectId, {
            name: document.getElementById('deploymentName').value,
            environment: document.getElementById('deploymentEnvironment').value,
        });
        document.getElementById('deploymentStatus').textContent = ok
            ? `Deployment ${data.name} is ${data.status}.`
            : data.detail || 'Deployment failed.';
    });
}

renderAuthState(null);
bindEvents();
