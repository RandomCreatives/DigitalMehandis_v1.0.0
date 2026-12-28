import axios from "axios";

// Same-origin base URL: Next.js rewrites /api/* to the backend
// (see next.config.js), so the browser never makes a cross-origin call.
const API_URL = "";

export const api = axios.create({
  baseURL: `${API_URL}/api/v1`,
  headers: { "Content-Type": "application/json" },
});

/** Turn an unknown axios/network failure into a message a person can act on. */
export function getApiErrorMessage(
  error: unknown,
  fallback = "Something went wrong. Please try again."
): string {
  if (axios.isAxiosError(error)) {
    if (!error.response) {
      return "Cannot connect to the server. Please check your connection and try again.";
    }

    const detail: unknown = error.response.data?.detail;
    if (typeof detail === "string" && detail.trim()) return detail;
    if (Array.isArray(detail)) {
      const messages = detail
        .map((item) => {
          if (typeof item === "string") return item;
          if (item && typeof item === "object" && "msg" in item) {
            return String((item as { msg?: unknown }).msg ?? "");
          }
          return "";
        })
        .filter(Boolean);
      if (messages.length) return messages.join(" ");
    }

    switch (error.response.status) {
      case 401:
        return "Invalid email or password. Please check them and try again.";
      case 409:
        return "An account with this email already exists. Please sign in instead.";
      case 422:
        return "Please check your details and try again.";
      case 413:
        return "This file is too large for a single request — it will be uploaded in chunks automatically. If it still fails, try a smaller file.";
      case 503:
        return "The service is temporarily unavailable. Please try again in a moment.";
      default:
        return error.response.status >= 500
          ? "The server had a problem. Please try again in a moment."
          : fallback;
    }
  }

  if (error instanceof Error && error.message.trim()) return error.message;
  return fallback;
}

// Attach access token to every request
api.interceptors.request.use((config) => {
  if (typeof window !== "undefined") {
    const token = localStorage.getItem("access_token");
    if (token) config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

// Auto-refresh on 401 (except for the auth endpoints themselves)
api.interceptors.response.use(
  (res) => res,
  async (error) => {
    const original = error.config;
    const url: string = original?.url ?? "";
    const isAuthEndpoint =
      url.includes("/auth/login") ||
      url.includes("/auth/register") ||
      url.includes("/auth/refresh-token");

    if (
      error.response?.status === 401 &&
      original &&
      !original._retry &&
      !isAuthEndpoint
    ) {
      original._retry = true;
      const refresh = localStorage.getItem("refresh_token");
      if (refresh) {
        try {
          const { data } = await axios.post(`${API_URL}/api/v1/auth/refresh-token`, { refresh_token: refresh });
          localStorage.setItem("access_token", data.access_token);
          localStorage.setItem("refresh_token", data.refresh_token);
          original.headers.Authorization = `Bearer ${data.access_token}`;
          return api(original);
        } catch {
          localStorage.removeItem("access_token");
          localStorage.removeItem("refresh_token");
          if (typeof window !== "undefined") window.location.href = "/auth/login";
        }
      }
    }
    return Promise.reject(error);
  }
);
