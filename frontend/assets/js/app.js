import * as api from './api.js';
import { clearSession, loadStoredSession, setSession, state } from './state.js';
import {
    populateProjectSelectors,
    renderAuthState,
    renderDatasetsList,
    renderProjects,
    renderSummary,
    showAuthFeedback,
    switchAuthTab,
} from './ui.js';

function requireSignedIn() {
    if (!state.currentUser) {
        showAuthFeedback('Please sign in first.');
        return false;
    }
    return true;
}

export async function loadDashboard() {
    if (!state.accessToken) {
        return;
    }
    const { ok, status, data } = await api.fetchDashboard();
    if (!ok) {
        if (status === 401) {
            clearSession();
            renderAuthState(null);
            showAuthFeedback('Your session expired. Please sign in again.');
        }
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
    document.getElementById('loginTabBtn').addEventListener('click', () => switchAuthTab('login'));
    document.getElementById('registerTabBtn').addEventListener('click', () => switchAuthTab('register'));
    document.getElementById('refreshDashboardBtn').addEventListener('click', loadDashboard);

    document.getElementById('logoutBtn').addEventListener('click', async () => {
        await api.logout();
        renderAuthState(null);
        showAuthFeedback('You have signed out cleanly.', 'success');
    });

    document.getElementById('loginForm').addEventListener('submit', async (event) => {
        event.preventDefault();
        showAuthFeedback('');
        const email = document.getElementById('loginEmail').value;
        const password = document.getElementById('loginPassword').value;
        const { ok, data } = await api.login(email, password);
        if (ok) {
            setSession(data.user, data.access_token, data.refresh_token);
            renderAuthState(data.user);
            await loadDashboard();
        } else {
            showAuthFeedback(api.extractErrorMessage(data, 'Login failed'));
        }
    });

    document.getElementById('registerForm').addEventListener('submit', async (event) => {
        event.preventDefault();
        showAuthFeedback('');
        const name = document.getElementById('registerName').value;
        const email = document.getElementById('registerEmail').value;
        const password = document.getElementById('registerPassword').value;
        const { ok, data } = await api.register(name, email, password);
        if (ok) {
            setSession(data.user, data.access_token, data.refresh_token);
            document.getElementById('registerForm').reset();
            renderAuthState(data.user);
            await loadDashboard();
        } else {
            showAuthFeedback(api.extractErrorMessage(data, 'Registration failed'));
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
            document.getElementById('uploadStatus').textContent = 'Select a project first.';
            return;
        }
        if (!files.length) {
            document.getElementById('uploadStatus').textContent = 'Select at least one file.';
            return;
        }
        const { ok, data } = await api.uploadDatasetFiles(projectId, files);
        if (ok) {
            document.getElementById('uploadStatus').textContent = `${data.uploaded_count} file(s) uploaded successfully.`;
            await loadDashboard();
            await loadDatasets(projectId);
        } else {
            document.getElementById('uploadStatus').textContent = api.extractErrorMessage(data, 'Upload failed.');
        }
    });

    document.getElementById('trainingForm').addEventListener('submit', async (event) => {
        event.preventDefault();
        if (!requireSignedIn()) return;
        const projectId = document.getElementById('trainingProjectSelect').value;
        if (!projectId) {
            document.getElementById('trainingStatus').textContent = 'Select a project first.';
            return;
        }
        const { ok, data } = await api.createTrainingRun(projectId, {
            name: document.getElementById('trainingName').value,
            framework: document.getElementById('trainingFramework').value,
            model: document.getElementById('trainingModel').value,
        });
        document.getElementById('trainingStatus').textContent = ok
            ? `Training run ${data.name} completed.`
            : api.extractErrorMessage(data, 'Training failed.');
        if (ok) await loadDashboard();
    });

    document.getElementById('evaluationForm').addEventListener('submit', async (event) => {
        event.preventDefault();
        if (!requireSignedIn()) return;
        const projectId = document.getElementById('evaluationProjectSelect').value;
        if (!projectId) {
            document.getElementById('evaluationStatus').textContent = 'Select a project first.';
            return;
        }
        const { ok, data } = await api.submitEvaluation(projectId, {
            metric: document.getElementById('evaluationMetric').value,
            score: parseFloat(document.getElementById('evaluationScore').value),
        });
        document.getElementById('evaluationStatus').textContent = ok
            ? `Evaluation score ${data.score} saved.`
            : api.extractErrorMessage(data, 'Evaluation submission failed.');
    });

    document.getElementById('deploymentForm').addEventListener('submit', async (event) => {
        event.preventDefault();
        if (!requireSignedIn()) return;
        const projectId = document.getElementById('deploymentProjectSelect').value;
        if (!projectId) {
            document.getElementById('deploymentStatus').textContent = 'Select a project first.';
            return;
        }
        const { ok, data } = await api.createDeployment(projectId, {
            name: document.getElementById('deploymentName').value,
            environment: document.getElementById('deploymentEnvironment').value,
        });
        document.getElementById('deploymentStatus').textContent = ok
            ? `Deployment ${data.name} is ${data.status}.`
            : api.extractErrorMessage(data, 'Deployment failed.');
    });
}

const restoredUser = loadStoredSession();
renderAuthState(restoredUser);
bindEvents();
if (restoredUser) {
    loadDashboard();
}
