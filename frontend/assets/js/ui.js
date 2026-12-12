const PROJECT_SELECT_IDS = [
    'projectSelect',
    'trainingProjectSelect',
    'evaluationProjectSelect',
    'deploymentProjectSelect',
    'assistantProjectSelect',
];

export function showAuthFeedback(message = '', type = 'error') {
    const el = document.getElementById('authFeedback');
    if (!message) {
        el.textContent = '';
        el.className = 'alert hidden';
        return;
    }
    el.textContent = message;
    el.className = `alert ${type === 'success' ? 'alert-success' : 'alert-error'}`;
}

export function switchAuthTab(mode) {
    const loginTab = document.getElementById('loginTabBtn');
    const registerTab = document.getElementById('registerTabBtn');
    const loginForm = document.getElementById('loginForm');
    const registerForm = document.getElementById('registerForm');
    showAuthFeedback('');

    const isRegister = mode === 'register';
    loginTab.classList.toggle('active', !isRegister);
    registerTab.classList.toggle('active', isRegister);
    loginForm.classList.toggle('hidden', isRegister);
    registerForm.classList.toggle('hidden', !isRegister);
}

export function renderAuthState(user) {
    const authPanel = document.getElementById('authPanel');
    const appContent = document.getElementById('appContent');
    const userBadge = document.getElementById('userBadge');
    const logoutBtn = document.getElementById('logoutBtn');
    const refreshBtn = document.getElementById('refreshDashboardBtn');
    const orgSwitcher = document.getElementById('orgSwitcher');

    if (user) {
        authPanel.style.display = 'none';
        appContent.style.display = 'block';
        userBadge.textContent = `Signed in as ${user.name}`;
        logoutBtn.classList.remove('hidden');
        refreshBtn.classList.remove('hidden');
        orgSwitcher.classList.remove('hidden');
    } else {
        authPanel.style.display = 'block';
        appContent.style.display = 'none';
        userBadge.textContent = '';
        logoutBtn.classList.add('hidden');
        refreshBtn.classList.add('hidden');
        orgSwitcher.classList.add('hidden');
    }
}

export function renderSummary(data) {
    const cards = document.getElementById('summaryCards');
    const totalRuns = data.total_training_runs ?? data.active_training_runs;
    cards.innerHTML = `
        <div class="card">
            <div class="muted">Total Projects</div>
            <h2>${data.total_projects}</h2>
        </div>
        <div class="card">
            <div class="muted">Active Training Runs</div>
            <h2>${data.active_training_runs} <span class="muted" style="font-size:0.85rem;font-weight:400;">/ ${totalRuns} total</span></h2>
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
            <td>${dataset.name} (v${dataset.version || 1})</td>
            <td>${dataset.source}</td>
            <td>${dataset.items} items</td>
            <td><span class="pill">${dataset.validation_status || 'pending'}</span></td>
            <td>
                <button type="button" class="btn-secondary" data-explore-ds="${dataset.id}">Explore</button>
                <button type="button" class="btn-secondary" data-validate-ds="${dataset.id}">Validate</button>
                <button type="button" class="btn-secondary" data-remediate-ds="${dataset.id}">Auto-Fix</button>
            </td>
        </tr>
    `,
        )
        .join('');
    container.innerHTML = `<table><thead><tr><th>Name</th><th>Source</th><th>Items</th><th>Health</th><th>Actions</th></tr></thead><tbody>${rows}</tbody></table>`;
}

export function renderValidationReport(report) {
    const el = document.getElementById('validationReportView');
    if (!report) {
        el.innerHTML = '';
        return;
    }
    const issuesHtml = (report.issues || [])
        .map((iss) => `<li><strong>${iss.type}</strong> (${iss.severity}): ${iss.message}</li>`)
        .join('');
    const tipsHtml = (report.suggestions || []).map((s) => `<li>${s}</li>`).join('');
    el.innerHTML = `
        <div class="card">
            <div><strong>Dataset #${report.dataset_id} Health: ${report.health_score}/100</strong> <span class="pill">${report.status}</span></div>
            <div class="muted">Items: ${report.total_items} | Corrupt: ${report.corrupt_count} | Duplicates: ${report.duplicate_count} | Unlabeled: ${report.unlabeled_count}</div>
            ${issuesHtml ? `<ul>${issuesHtml}</ul>` : '<div class="muted">No issues detected.</div>'}
            ${tipsHtml ? `<div class="muted">Suggestions:</div><ul>${tipsHtml}</ul>` : ''}
        </div>
    `;
}

export function renderOrganizations(orgs, activeOrgId) {
    const switcher = document.getElementById('orgSwitcher');
    switcher.innerHTML = orgs
        .map((org) => `<option value="${org.id}">${org.name} (${org.role})</option>`)
        .join('');
    if (activeOrgId && orgs.some((org) => String(org.id) === String(activeOrgId))) {
        switcher.value = String(activeOrgId);
    }
}

export function renderOrgMembers(members) {
    const container = document.getElementById('orgMembersView');
    if (!members.length) {
        container.innerHTML = '<div class="muted">No members found.</div>';
        return;
    }
    const rows = members
        .map(
            (m) => `
        <tr>
            <td>${m.name}</td>
            <td>${m.email}</td>
            <td><span class="pill">${m.role}</span></td>
        </tr>
    `,
        )
        .join('');
    container.innerHTML = `<table><thead><tr><th>Name</th><th>Email</th><th>Role</th></tr></thead><tbody>${rows}</tbody></table>`;
}
