export const incident = {
  getIncidents: async (severity?: string, status?: string) => {
    const response = await fetch(`/api/incidents?severity=${severity || ""}&status=${status || ""}`);
    if (!response.ok) throw new Error("Failed to fetch incidents");
    return response.json();
  },

  getIncident: async (incidentId: string) => {
    const response = await fetch(`/api/incidents/${incidentId}`);
    if (!response.ok) throw new Error("Failed to fetch incident");
    return response.json();
  },

  createIncident: async (input) => {
    const response = await fetch("/api/incidents", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(input),
    });
    if (!response.ok) throw new Error("Failed to create incident");
    return response.json();
  },

  updateIncidentStatus: async (incidentId: string, status: string, note?: string) => {
    const response = await fetch(`/api/incidents/${incidentId}/status`, {
      method: "PUT",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ status, note }),
    });
    if (!response.ok) throw new Error("Failed to update incident status");
    return response.json();
  },

  getIncidentHistory: async (incidentId: string) => {
    const response = await fetch(`/api/incidents/${incidentId}/history`);
    if (!response.ok) throw new Error("Failed to fetch incident history");
    return response.json();
  },

  getSecurityStats: async () => {
    const response = await fetch("/api/dashboard/stats");
    if (!response.ok) throw new Error("Failed to fetch security stats");
    return response.json();
  },
};

export const events = {
  getSecurityEvents: async (limit?: number) => {
    const params = limit ? `?limit=${limit}` : "";
    const response = await fetch(`/api/security-events${params}`);
    if (!response.ok) throw new Error("Failed to fetch security events");
    return response.json();
  },

  getSecurityEvent: async (eventId: string) => {
    const response = await fetch(`/api/security-events/${eventId}`);
    if (!response.ok) throw new Error("Failed to fetch security event");
    return response.json();
  },

  getEndpoints: async () => {
    const response = await fetch(`/api/endpoints`);
    if (!response.ok) throw new Error("Failed to fetch endpoints");
    return response.json();
  },

  ingestEvent: async (input) => {
    const response = await fetch("/api/ingest-event", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(input),
    });
    if (!response.ok) throw new Error("Failed to ingest event");
    return response.json();
  },
};

export const dashboard = {
  getDashboardStats: async () => {
    const response = await fetch("/api/dashboard/stats");
    if (!response.ok) throw new Error("Failed to fetch dashboard stats");
    return response.json();
  },

  getRecommendedActions: async (incidentId: string) => {
    const response = await fetch(`/api/dashboard/recommended-actions?incidentId=${incidentId}`);
    if (!response.ok) throw new Error("Failed to fetch recommended actions");
    return response.json();
  },

  approveResponseAction: async (actionId: string, approvedBy: string, decisionNote?: string) => {
    const response = await fetch("/api/dashboard/approve-action", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ actionId, approvedBy, decisionNote }),
    });
    if (!response.ok) throw new Error("Failed to approve action");
    return response.json();
  },

  rejectResponseAction: async (actionId: string, rejectedBy: string, decisionNote?: string) => {
    const response = await fetch("/api/dashboard/reject-action", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ actionId, rejectedBy, decisionNote }),
    });
    if (!response.ok) throw new Error("Failed to reject action");
    return response.json();
  },
};

export const audit = {
  getAuditLogs: async (limit?: number, category?: string) => {
    const params = [["limit", limit ?? 50], ["category", category || ""]]
      .filter(([_, v]) => v != null)
      .map(([k, v]) => `${k}=${v}`)
      .join("&");
    const response = await fetch(`/api/audit-logs${params ? `?${params}` : ""}`);
    if (!response.ok) throw new Error("Failed to fetch audit logs");
    return response.json();
  },

  getInvestigations: async (limit?: number) => {
    const params = [`limit=${limit ?? 50}`].join("&");
    const response = await fetch(`/api/audit-investigations?${params}`);
    if (!response.ok) throw new Error("Failed to fetch investigations");
    return response.json();
  },
};