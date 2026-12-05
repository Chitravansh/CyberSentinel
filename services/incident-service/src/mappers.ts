import { SecurityEvent, ResponseAction } from "./types";

export function parseIndicators(raw: string): string[] {
  try {
    const parsed = JSON.parse(raw);
    return Array.isArray(parsed) ? parsed.map(String) : [];
  } catch {
    return [];
  }
}

export function eventFromRow(row: Record<string, unknown>): SecurityEvent {
  const e = new SecurityEvent();
  e.id = String(row.id);
  e.eventType = String(row.event_type);
  e.timestamp = String(row.timestamp);
  e.endpointId = String(row.endpoint_id);
  e.sourceIp = String(row.source_ip);
  e.description = String(row.description);
  e.rawPayload = String(row.raw_payload);
  e.riskScore = Number(row.risk_score);
  e.severity = String(row.severity);
  e.indicators = parseIndicators(String(row.indicators ?? "[]"));
  e.explanation = String(row.explanation);
  e.mitigation = String(row.mitigation);
  e.analyzed = Number(row.analyzed) === 1;
  e.incidentId = String(row.incident_id);
  return e;
}

export function actionFromRow(row: Record<string, unknown>): ResponseAction {
  const a = new ResponseAction();
  a.id = String(row.id);
  a.incidentId = String(row.incident_id);
  a.actionType = String(row.action_type);
  a.description = String(row.description);
  a.status = String(row.status);
  a.riskLevel = String(row.risk_level);
  a.requestedAt = String(row.requested_at);
  a.decidedAt = String(row.decided_at);
  a.decidedBy = String(row.decided_by);
  a.decisionNote = String(row.decision_note);
  return a;
}
