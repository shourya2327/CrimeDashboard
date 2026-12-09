window.AppAuth = (() => {
  const TOKEN_KEY = "aegis_auth_token";
  const USER_KEY = "aegis_auth_user";

  function saveSession(token, user) {
    localStorage.setItem(TOKEN_KEY, token);
    localStorage.setItem(USER_KEY, JSON.stringify(user));
  }

  function clearSession() {
    localStorage.removeItem(TOKEN_KEY);
    localStorage.removeItem(USER_KEY);
  }

  function getToken() {
    return localStorage.getItem(TOKEN_KEY);
  }

  function getUser() {
    try {
      const raw = localStorage.getItem(USER_KEY);
      return raw ? JSON.parse(raw) : null;
    } catch {
      return null;
    }
  }

  function isAuthenticated() {
    return Boolean(getToken() && getUser());
  }

  function getInitials(name) {
    const parts = String(name || "AC").trim().split(/\s+/);
    return parts.slice(0, 2).map((p) => p[0]?.toUpperCase() || "").join("") || "AC";
  }

  return {
    saveSession,
    clearSession,
    getToken,
    getUser,
    isAuthenticated,
    getInitials,
  };
})();
