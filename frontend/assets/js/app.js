import * as api from './api.js';
import { initAnnotator, openAnnotator } from './annotator.js';
import { getActiveDatasetId, initExplorer, loadExplorer, setOnSelectItem } from './explorer.js';
import { clearSession, loadStoredSession, setSession, state } from './state.js';
import { initTrainingMonitor, refreshTrainingMonitor } from './training_monitor.js';
import { initWizard, loadModelZoo, setOnWizardComplete } from './wizard.js';
import {
    populateProjectSelectors,
    renderAuthState,
    renderDatasetsList,
    renderOrgMembers,
    renderOrganizations,
    renderProjects,
    renderSummary,
    renderValidationReport,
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

export async function loadOrganizations() {
    if (!state.accessToken) return;
    const { ok, data } = await api.fetchOrganizations();
    if (!ok || !Array.isArray(data)) return;
    if (!state.activeOrgId && data.length) {
        state.activeOrgId = data[0].id;
    }
    renderOrganizations(data, state.activeOrgId);
    if (state.activeOrgId) {
        const membersRes = await api.fetchOrgMembers(state.activeOrgId);
        if (membersRes.ok) renderOrgMembers(membersRes.data);
    }
}

export async function loadDashboard() {
    if (!state.accessToken) {
        return;
    }
    await loadOrganizations();
    await loadModelZoo();
    const { ok, status, data } = await api.fetchDashboard(state.activeOrgId);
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
    await refreshTrainingMonitor();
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
    document.getElementById('orgSwitcher').addEventListener('change', async (event) => {
        state.activeOrgId = Number(event.target.value);
        await loadDashboard();
    });

    document.getElementById('orgForm').addEventListener('submit', async (event) => {
        event.preventDefault();
        if (!requireSignedIn()) return;
        const name = document.getElementById('orgName').value;
        const { ok, data } = await api.createOrganization(name);
        if (ok) {
            state.activeOrgId = data.id;
            document.getElementById('orgForm').reset();
            document.getElementById('teamStatus').textContent = `Organization "${data.name}" created.`;
            await loadDashboard();
        } else {
            document.getElementById('teamStatus').textContent = api.extractErrorMessage(data, 'Could not create organization.');
        }
    });

    document.getElementById('inviteForm').addEventListener('submit', async (event) => {
        event.preventDefault();
        if (!requireSignedIn() || !state.activeOrgId) return;
        const email = document.getElementById('inviteEmail').value;
        const role = document.getElementById('inviteRole').value;
        const { ok, data } = await api.inviteOrgMember(state.activeOrgId, email, role);
        if (ok) {
            document.getElementById('inviteForm').reset();
            document.getElementById('teamStatus').textContent = `Invited ${data.email} as ${data.role}.`;
            await loadOrganizations();
        } else {
            document.getElementById('teamStatus').textContent = api.extractErrorMessage(data, 'Invite failed.');
        }
    });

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
        const { ok, data } = await api.createProject(name, description, state.activeOrgId);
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

    document.getElementById('datasetsView').addEventListener('click', async (event) => {
        const exploreId = event.target.getAttribute('data-explore-ds');
        const validateId = event.target.getAttribute('data-validate-ds');
        const remediateId = event.target.getAttribute('data-remediate-ds');
        if (exploreId) {
            await loadExplorer(Number(exploreId));
        } else if (validateId) {
            const { ok, data } = await api.validateDataset(validateId);
            if (ok) renderValidationReport(data);
        } else if (remediateId) {
            const { ok, data } = await api.remediateDataset(remediateId);
            if (ok) {
                renderValidationReport(data.validation);
                const projectId = document.getElementById('projectSelect').value;
                if (projectId) await loadDatasets(projectId);
            }
        }
    });

    document.getElementById('autoLabelDatasetBtn').addEventListener('click', async () => {
        const dsId = getActiveDatasetId();
        if (!dsId) return;
        const label = document.getElementById('annotationLabelInput').value.trim() || 'object';
        const { ok, data } = await api.autoLabelDataset(dsId, label);
        if (ok) {
            document.getElementById('annotationStatus').textContent = `Auto-labeled ${data.created_count} item(s).`;
            await loadExplorer(dsId);
        }
    });

    document.getElementById('augmentDatasetBtn').addEventListener('click', async () => {
        const dsId = getActiveDatasetId();
        if (!dsId) return;
        const { ok, data } = await api.augmentDataset(dsId, {
            resize_width: 224,
            resize_height: 224,
            horizontal_flip: true,
            brightness: 1.1,
        });
        if (ok) {
            document.getElementById('uploadStatus').textContent = `Created augmented dataset "${data.name}" (v${data.version}, ${data.items} items).`;
            const projectId = document.getElementById('projectSelect').value;
            if (projectId) await loadDatasets(projectId);
        }
    });

    document.getElementById('exportDatasetBtn').addEventListener('click', async () => {
        const dsId = getActiveDatasetId();
        if (!dsId) return;
        const format = document.getElementById('exportFormatSelect').value;
        await api.downloadDatasetExport(dsId, format);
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
initExplorer();
initAnnotator();
initWizard();
initTrainingMonitor();
setOnSelectItem((datasetId, item) => openAnnotator(datasetId, item));
setOnWizardComplete(() => loadDashboard());
bindEvents();
if (restoredUser) {
    loadDashboard();
}
