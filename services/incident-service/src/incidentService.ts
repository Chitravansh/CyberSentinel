import { getDb, nextId, isoNow } from "./db";
import { seedIfEmpty } from "./seed";
import { Incident, CreateIncidentInput, AuditLog, SecurityStats } from "./types";

let seeded = false;

function ensureSeeded(db: import("./db").SqliteDb): void {
  if (seeded) return;
  seedIfEmpty(db);
  seeded = true;
}

function writeIncidentAudit(
  db: import("./db").SqliteDb,
  action: string,
  actor: string,
  entityId: string,
  details: string
): void {
  const id = nextId(db, "audit_logs", "AUD-", 1000);
  db.prepare(
    `INSERT INTO audit_logs (id, timestamp, category, action, actor, entity_type, entity_id, details)
     VALUES (?, ?, 'incident', ?, ?, 'incident', ?, ?)`
  ).run(id, isoNow(), action, actor, entityId, details);
}

function toIncident(row: Record<string, unknown>): Incident {
  const i = new Incident();
  i.id = String(row.id);
  i.title = String(row.title);
  i.description = String(row.description);
  i.severity = String(row.severity);
  i.status = String(row.status);
  i.category = String(row.category);
  i.riskScore = Number(row.risk_score);
  i.endpointId = String(row.endpoint_id);
  i.sourceEventId = String(row.source_event_id);
  i.assignee = String(row.assignee);
  i.createdAt = String(row.created_at);
  i.updatedAt = String(row.updated_at);
  return i;
}

function toIncidentList(rows: Record<string, unknown>[]): Incident[] {
  return rows.map(toIncident);
}

function generateResponseActions(
  db: import("./db").SqliteDb,
  incidentId: string,
  category: string,
  severity: string,
  riskScore: number,
  now: string
): void {
  const plans: { actionType: string; description: string; riskLevel: string }[] = [];
  switch (category) {
    case "brute_force":
      plans.push({ actionType: "block_ip", description: "Block the attacking source IP at the edge firewall", riskLevel: "medium" });
      plans.push({ actionType: "investigate_account", description: "Investigate the targeted account and force credential reset", riskLevel: "high" });
      if (severity === "critical") {
        plans.push({ actionType: "isolate_endpoint", description: "Isolate the targeted endpoint while credentials are secured", riskLevel: "high" });
      }
      break;
    case "suspicious_outbound":
      plans.push({ actionType: "block_ip", description: "Block the suspicious destination IP/domain at proxy and DNS", riskLevel: "medium" });
      plans.push({ actionType: "investigate_account", description: "Investigate the session and capture PCAP for the transfer", riskLevel: "high" });
      break;
    case "unusual_login":
      plans.push({ actionType: "investigate_account", description: "Revoke sessions and investigate the account for compromise", riskLevel: "high" });
      plans.push({ actionType: "escalate_incident", description: "Escalate to identity team for MFA and session review", riskLevel: "medium" });
      break;
    case "suspicious_process":
      plans.push({ actionType: "isolate_endpoint", description: "Isolate the endpoint and quarantine the suspicious process", riskLevel: "high" });
      plans.push({ actionType: "investigate_account", description: "Investigate the user session and collect forensic artifacts", riskLevel: "medium" });
      break;
    case "network_anomaly":
      plans.push({ actionType: "escalate_incident", description: "Escalate to network security for traffic sinkholing", riskLevel: "medium" });
      plans.push({ actionType: "block_ip", description: "Block the anomalous destinations identified in the analysis", riskLevel: "medium" });
      break;
    default:
      plans.push({ actionType: "escalate_incident", description: "Escalate the incident for analyst review", riskLevel: "medium" });
  }
  if (riskScore >= 85 && !plans.some((p) => p.actionType === "isolate_endpoint")) {
    plans.push({ actionType: "isolate_endpoint", description: "Isolate the affected endpoint pending investigation", riskLevel: "high" });
  }
  const insert = db.prepare(
    `INSERT INTO response_actions
       (id, incident_id, action_type, description, status, risk_level, requested_at, decided_at, decided_by, decision_note)
     VALUES (?, ?, ?, ?, 'pending', ?, ?, '', '', '')`
  );
  for (const plan of plans) {
    const actionId = nextId(db, "response_actions", "ACT-", 5000);
    insert.run(actionId, incidentId, plan.actionType, plan.description, plan.riskLevel, now);
    const auditId = nextId(db, "audit_logs", "AUD-", 1000);
    db.prepare(
      `INSERT INTO audit_logs (id, timestamp, category, action, actor, entity_type, entity_id, details)
       VALUES (?, ?, 'response', 'action_requested', 'system', 'response_action', ?, ?)`
    ).run(auditId, now, actionId, `${plan.actionType} recommended for ${incidentId}: ${plan.description}`);
  }
}

export class IncidentService {
  static getIncidents(severity: string, status: string): Incident[] {
    const db = getDb();
    ensureSeeded(db);
    const clauses: string[] = [];
    const params: string[] = [];
    if (severity && severity !== "all") {
      clauses.push("severity = ?");
      params.push(severity);
    }
    if (status && status !== "all") {
      clauses.push("status = ?");
      params.push(status);
    }
    const where = clauses.length > 0 ? `WHERE ${clauses.join(" AND ")}` : "";
    const rows = db
      .prepare(`SELECT * FROM incidents ${where} ORDER BY created_at DESC`)
      .all(...params) as Record<string, unknown>[];
    return toIncidentList(rows);
  }

  static getIncident(incidentId: string): Incident {
    const db = getDb();
    ensureSeeded(db);
    const row = db.prepare("SELECT * FROM incidents WHERE id = ?").get(incidentId) as
      | Record<string, unknown>
      | undefined;
    if (!row) throw new Error(`Incident not found: ${incidentId}`);
    return toIncident(row);
  }

  static createIncident(input: CreateIncidentInput): Incident {
    const db = getDb();
    ensureSeeded(db);
    if (!input.title) throw new Error("title is required");
    if (!["critical", "high", "medium", "low"].includes(input.severity)) {
      throw new Error(`Invalid severity: ${input.severity}`);
    }
    const id = nextId(db, "incidents", "INC-", 1000);
    const now = isoNow();
    db.prepare(
      `INSERT INTO incidents
         (id, title, description, severity, status, category, risk_score,
          endpoint_id, source_event_id, assignee, created_at, updated_at)
       VALUES (?, ?, ?, ?, 'open', ?, ?, ?, '', ?, ?, ?)`
    ).run(
      id,
      input.title,
      input.description,
      input.severity,
      input.category,
      Math.max(0, Math.min(100, Math.round(input.riskScore))),
      input.endpointId,
      input.sourceEventId,
      now,
      now
    );
    writeIncidentAudit(
      db,
      "incident_created",
      "threat-engine",
      id,
      `Incident ${id} created (severity=${input.severity}, risk=${input.riskScore}, category=${input.category})`
    );
    generateResponseActions(db, id, input.category, input.severity, input.riskScore, now);
    const row = db.prepare("SELECT * FROM incidents WHERE id = ?").get(id) as Record<string, unknown>;
    return toIncident(row);
  }

  static updateIncidentStatus(incidentId: string, status: string, note: string): Incident {
    const db = getDb();
    ensureSeeded(db);
    const allowed = ["open", "investigating", "contained", "resolved"];
    if (!allowed.includes(status)) throw new Error(`Invalid status: ${status}`);
    const row = db.prepare("SELECT * FROM incidents WHERE id = ?").get(incidentId) as
      | Record<string, unknown>
      | undefined;
    if (!row) throw new Error(`Incident not found: ${incidentId}`);
    const now = isoNow();
    db.prepare("UPDATE incidents SET status = ?, updated_at = ? WHERE id = ?").run(status, now, incidentId);
    writeIncidentAudit(
      db,
      "incident_status_changed",
      "analyst",
      incidentId,
      `Status changed from ${row.status} to ${status}${note ? ` — ${note}` : ""}`
    );
    const updated = db.prepare("SELECT * FROM incidents WHERE id = ?").get(incidentId) as Record<string, unknown>;
    return toIncident(updated);
  }

  static assignIncident(incidentId: string, assignee: string): Incident {
    const db = getDb();
    ensureSeeded(db);
    const row = db.prepare("SELECT * FROM incidents WHERE id = ?").get(incidentId) as
      | Record<string, unknown>
      | undefined;
    if (!row) throw new Error(`Incident not found: ${incidentId}`);
    const now = isoNow();
    db.prepare("UPDATE incidents SET assignee = ?, updated_at = ? WHERE id = ?").run(assignee, now, incidentId);
    writeIncidentAudit(
      db,
      "incident_assigned",
      "analyst",
      incidentId,
      `Assigned to ${assignee}${row.assignee ? ` (previously ${row.assignee})` : ""}`
    );
    const updated = db.prepare("SELECT * FROM incidents WHERE id = ?").get(incidentId) as Record<string, unknown>;
    return toIncident(updated);
  }

  static getIncidentHistory(incidentId: string): Array<AuditLog> {
    const db = getDb();
    ensureSeeded(db);
    const exists = db.prepare("SELECT id FROM incidents WHERE id = ?").get(incidentId);
    if (!exists) throw new Error(`Incident not found: ${incidentId}`);
    const rows = db
      .prepare(
        `SELECT * FROM audit_logs
         WHERE entity_id = ?
            OR entity_id IN (SELECT id FROM response_actions WHERE incident_id = ?)
         ORDER BY timestamp DESC, id DESC`
      )
      .all(incidentId, incidentId) as Record<string, unknown>[];
    return rows.map((r): AuditLog => {
      const a = new AuditLog();
      a.id = String(r.id);
      a.timestamp = String(r.timestamp);
      a.category = String(r.category);
      a.action = String(r.action);
      a.actor = String(r.actor);
      a.entityType = String(r.entity_type);
      a.entityId = String(r.entity_id);
      a.details = String(r.details);
      return a;
    });
  }

  static getSecurityStats(): SecurityStats {
    const db = getDb();
    ensureSeeded(db);
    const bySeverity = db
      .prepare("SELECT severity, COUNT(*) AS c FROM incidents GROUP BY severity")
      .all() as { severity: string; c: number }[];
    const counts: Record<string, number> = { critical: 0, high: 0, medium: 0, low: 0 };
    let total = 0;
    for (const row of bySeverity) {
      counts[row.severity] = row.c;
      total += row.c;
    }
    const resolved = Number(
      (db.prepare("SELECT COUNT(*) AS c FROM incidents WHERE status = 'resolved'").get() as { c: number }).c
    );
    const avgRow = db.prepare("SELECT AVG(risk_score) AS a FROM incidents").get() as { a: number | null };
    const stats = new SecurityStats();
    stats.totalIncidents = total;
    stats.critical = counts.critical;
    stats.high = counts.high;
    stats.medium = counts.medium;
    stats.low = counts.low;
    stats.resolved = resolved;
    stats.openIncidents = total - resolved;
    stats.avgRiskScore = avgRow.a === null ? 0 : Math.round(avgRow.a * 10) / 10;
    return stats;
  }
}
