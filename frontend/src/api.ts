import type { DependencyHealth, Incident, ValidationResult } from "./types";

const API_BASE = (import.meta.env.VITE_API_BASE_URL || "/api").replace(/\/$/, "");

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(`${API_BASE}${path}`, {
    ...init,
    headers: {
      ...(init?.body ? { "Content-Type": "application/json" } : {}),
      ...(init?.headers || {}),
    },
  });

  if (!response.ok) {
    let detail = `Request failed (${response.status})`;
    try {
      const body = await response.json();
      detail = body.detail || body.message || detail;
    } catch {
      // Keep the HTTP status message when the response isn't JSON.
    }
    throw new Error(detail);
  }

  return response.json() as Promise<T>;
}

export const api = {
  health: () => request<{ status: string }>("/health"),
  dependencyHealth: () => request<DependencyHealth>("/health/dependencies"),
  listIncidents: (limit = 20) =>
    request<Incident[]>(`/incidents?limit=${limit}`),
  getIncident: (id: string) =>
    request<Incident>(`/incidents/${encodeURIComponent(id)}`),
  runInvestigation: () =>
    request<Incident>("/investigations/run", { method: "POST" }),
  validate: (id: string) =>
    request<ValidationResult>(`/incidents/${encodeURIComponent(id)}/validate`, {
      method: "POST",
    }),
  approve: (id: string, approver: string) =>
    request<Incident>(`/incidents/${encodeURIComponent(id)}/approve`, {
      method: "POST",
      body: JSON.stringify({ approver }),
    }),
};

export const apiBaseUrl = API_BASE;
