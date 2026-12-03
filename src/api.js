const API_ROOT = import.meta.env.VITE_API_URL || "/api";

export async function api(path, options = {}) {
  let token = localStorage.getItem("auranest_token");
  const isFormData = options.body instanceof FormData;
  const headers = { ...(isFormData ? {} : { "Content-Type": "application/json" }), ...options.headers };
  if (token) headers.Authorization = `Bearer ${token}`;
  let response = await fetch(`${API_ROOT}${path}`, { ...options, headers });
  if (response.status === 401 && token && !path.includes("/auth/token/refresh/")) {
    const refresh = localStorage.getItem("auranest_refresh");
    if (refresh) {
      const renewal = await fetch(`${API_ROOT}/auth/token/refresh/`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ refresh }),
      });
      if (renewal.ok) {
        const renewed = await renewal.json();
        token = renewed.access;
        localStorage.setItem("auranest_token", token);
        headers.Authorization = `Bearer ${token}`;
        response = await fetch(`${API_ROOT}${path}`, { ...options, headers });
      } else {
        localStorage.removeItem("auranest_token");
        localStorage.removeItem("auranest_refresh");
        localStorage.removeItem("auranest_user");
      }
    }
  }
  if (!response.ok) {
    const body = await response.json().catch(() => ({}));
    throw new Error(body.detail || body.error || Object.values(body).flat().join(" ") || "Something went wrong.");
  }
  if (response.status === 204) return null;
  return response.json();
}

export function imageUrl(url) {
  return url || "/auranest-image-fallback.svg";
}

export function money(value) {
  return new Intl.NumberFormat("en-IN", { style: "currency", currency: "INR", maximumFractionDigits: 0 }).format(Number(value || 0));
}
