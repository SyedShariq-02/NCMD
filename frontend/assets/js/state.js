export const state = {
    currentUser: null,
    accessToken: null,
};

export function setSession(user, token) {
    state.currentUser = user;
    state.accessToken = token;
}

export function clearSession() {
    state.currentUser = null;
    state.accessToken = null;
}
