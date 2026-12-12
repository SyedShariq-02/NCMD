const STORAGE_KEY = 'vision_studio_session';

export const state = {
    currentUser: null,
    accessToken: null,
    refreshToken: null,
    activeOrgId: null,
};

export function loadStoredSession() {
    try {
        const raw = localStorage.getItem(STORAGE_KEY);
        if (!raw) return null;
        const parsed = JSON.parse(raw);
        if (parsed && parsed.accessToken && parsed.user) {
            state.currentUser = parsed.user;
            state.accessToken = parsed.accessToken;
            state.refreshToken = parsed.refreshToken || null;
            return state.currentUser;
        }
    } catch {
        clearSession();
    }
    return null;
}

export function setSession(user, accessToken, refreshToken = null) {
    state.currentUser = user;
    state.accessToken = accessToken;
    state.refreshToken = refreshToken;
    try {
        localStorage.setItem(
            STORAGE_KEY,
            JSON.stringify({ user, accessToken, refreshToken }),
        );
    } catch {
        // Ignore storage errors in restricted browsing modes.
    }
}

export function clearSession() {
    state.currentUser = null;
    state.accessToken = null;
    state.refreshToken = null;
    try {
        localStorage.removeItem(STORAGE_KEY);
    } catch {
        // Ignore storage errors.
    }
}
