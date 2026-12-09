window.AppAPI = (() => {
  const BASE_URL = "";

  function getHeaders(extra = {}) {
    const token = localStorage.getItem("aegis_auth_token");
    const headers = { ...extra };
    if (token) {
      headers["Authorization"] = `Bearer ${token}`;
    }
    return headers;
  }

  async function request(path, options = {}) {
    const isFormData = options.body instanceof FormData;
    const headers = getHeaders(
      isFormData ? options.headers || {} : { "Content-Type": "application/json", ...(options.headers || {}) }
    );

    const response = await fetch(`${BASE_URL}${path}`, {
      ...options,
      headers,
    });

    const contentType = response.headers.get("content-type") || "";
    const payload = contentType.includes("application/json")
      ? await response.json()
      : await response.text();

    if (!response.ok) {
      const detail = typeof payload === "object" && payload?.detail ? payload.detail : "Request failed.";
      throw new Error(detail);
    }
    return payload;
  }

  function buildQuery(params = {}) {
    const q = new URLSearchParams();
    Object.entries(params).forEach(([key, val]) => {
      if (val !== undefined && val !== null && val !== "" && val !== "All") {
        q.set(key, String(val));
      }
    });
    const str = q.toString();
    return str ? `?${str}` : "";
  }

  return {
    request,
    buildQuery,
    login: (body) => request("/api/auth/login", { method: "POST", body: JSON.stringify(body) }),
    register: (body) => request("/api/auth/register", { method: "POST", body: JSON.stringify(body) }),
    getFilters: () => request("/api/filters"),
    getDashboard: (filters) => request(`/api/dashboard${buildQuery(filters)}`),
    getAnalytics: (filters) => request(`/api/analytics${buildQuery(filters)}`),
    getHotspots: (filters) => request(`/api/hotspots${buildQuery(filters)}`),
    getRecords: (filters) => request(`/api/records${buildQuery(filters)}`),
    createRecord: (body) => request("/api/records", { method: "POST", body: JSON.stringify(body) }),
    predictCrime: (body) => request("/api/predict", { method: "POST", body: JSON.stringify(body) }),
    getUploadLogs: () => request("/api/upload/logs"),
    uploadCSV: (formData) => request("/api/upload", { method: "POST", body: formData }),
  };
})();
