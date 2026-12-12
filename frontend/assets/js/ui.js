const PROJECT_SELECT_IDS = [
    'projectSelect',
    'trainingProjectSelect',
    'evaluationProjectSelect',
    'deploymentProjectSelect',
];

export function renderAuthState(user) {
    const authPanel = document.getElementById('authPanel');
    const appContent = document.getElementById('appContent');
    const userBadge = document.getElementById('userBadge');
    if (user) {
        authPanel.style.display = 'none';
        appContent.style.display = 'block';
        userBadge.textContent = `Signed in as ${user.name}`;
    } else {
        authPanel.style.display = 'block';
        appContent.style.display = 'none';
        userBadge.textContent = '';
    }
}

export function renderSummary(data) {
    const cards = document.getElementById('summaryCards');
    cards.innerHTML = `
        <div class="card">
            <div class="muted">Total Projects</div>
            <h2>${data.total_projects}</h2>
        </div>
        <div class="card">
            <div class="muted">Active Training Runs</div>
            <h2>${data.active_training_runs}</h2>
        </div>
        <div class="card">
            <div class="muted">Storage Used</div>
            <h2>${data.storage_used_gb} GB</h2>
        </div>
    `;
}

export function renderProjects(projects) {
    const container = document.getElementById('projectsTable');
    const rows = projects
        .map(
            (project) => `
        <tr>
            <td>${project.name}</td>
            <td>${project.description}</td>
            <td>${project.datasets} datasets</td>
            <td>${project.training_runs} runs</td>
            <td><span class="pill">${project.status}</span></td>
        </tr>
    `,
        )
        .join('');
    container.innerHTML = `<table><thead><tr><th>Project</th><th>Description</th><th>Datasets</th><th>Runs</th><th>Status</th></tr></thead><tbody>${rows}</tbody></table>`;
}

export function populateProjectSelectors(projects) {
    PROJECT_SELECT_IDS.forEach((id) => {
        const select = document.getElementById(id);
        const currentValue = select.value;
        select.innerHTML =
            '<option value="">Select project</option>' +
            projects
                .map((project) => `<option value="${project.id}">${project.name} (#${project.id})</option>`)
                .join('');
        if (projects.some((project) => String(project.id) === currentValue)) {
            select.value = currentValue;
        }
    });
}

export function renderDatasetsList(datasets) {
    const container = document.getElementById('datasetsView');
    if (!datasets.length) {
        container.innerHTML = '<div class="muted">No datasets yet.</div>';
        return;
    }
    const rows = datasets
        .map(
            (dataset) => `
        <tr>
            <td>${dataset.name}</td>
            <td>${dataset.source}</td>
            <td>${dataset.items} items</td>
        </tr>
    `,
        )
        .join('');
    container.innerHTML = `<table><thead><tr><th>Name</th><th>Source</th><th>Items</th></tr></thead><tbody>${rows}</tbody></table>`;
}
