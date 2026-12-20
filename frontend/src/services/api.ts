const API_URL = import.meta.env.VITE_API_URL ?? "";

export async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(`${API_URL}${path}`, {
    ...init,
    headers: { "Content-Type": "application/json", ...init?.headers },
  });
  if (!response.ok) {
    const body = await response.json().catch(() => null);
    throw new Error(body?.detail ?? `Request failed (${response.status})`);
  }
  return response.json() as Promise<T>;
}

export const api = {
  machines: () => request<any[]>("/api/machines"),
  analytics: () => request<any>("/api/analytics/overview"),
  alerts: () => request<any[]>("/api/alerts"),
  workflows: () => request<any[]>("/api/workflows"),
  logs: () => request<any[]>("/api/agents/logs"),
  agentStatus: () => request<any>("/api/agents/status"),
  settings: () => request<any>("/api/settings/status"),
  simulationStatus: () => request<{ running: boolean }>("/api/simulation/status"),
  digitalTwin: () => request<any>("/api/digital-twin/state"),
  history: (machineId: string) => request<any[]>(`/api/sensors/history/${machineId}?limit=30`),
  start: () => request<any>("/api/simulation/start", { method: "POST" }),
  stop: () => request<any>("/api/simulation/stop", { method: "POST" }),
  analyze: (machineId: string) => request<any>(`/api/agents/analyze/${machineId}`, { method: "POST" }),
  inject: (machineId: string, anomaly_type: string) =>
    request<any>("/api/simulation/inject-anomaly", { method: "POST", body: JSON.stringify({ machine_id: machineId, anomaly_type }) }),
  reset: (machineId: string) => request<any>(`/api/simulation/reset/${machineId}`, { method: "POST" }),
  approval: (workflowId: string, approved: boolean) =>
    request<any>(`/api/workflows/${workflowId}/${approved ? "approve" : "reject"}`, {
      method: "POST", body: JSON.stringify({ actor: "dashboard-operator", comment: "Recorded from operator dashboard" }),
    }),
  acknowledge: (alertId: string) => request<any>(`/api/alerts/${alertId}/acknowledge`, { method: "POST" }),
  exportTwin: async () => {
    const response = await fetch(`${API_URL}/api/digital-twin/export`, { method: "POST" });
    if (!response.ok) {
      const body = await response.json().catch(() => null);
      throw new Error(body?.detail ?? `USD export failed (${response.status})`);
    }
    const url = URL.createObjectURL(await response.blob());
    const link = document.createElement("a");
    link.href = url;
    link.download = "factorymind.usda";
    link.click();
    URL.revokeObjectURL(url);
  },
};

const websocketProtocol = window.location.protocol === "https:" ? "wss:" : "ws:";
export const WS_URL = import.meta.env.VITE_WS_URL ?? `${websocketProtocol}//${window.location.host}/ws/factory`;
