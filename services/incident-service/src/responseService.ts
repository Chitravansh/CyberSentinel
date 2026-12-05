import { getDb, nextId, isoNow } from "./db";
import { seedIfEmpty } from "./seed";
import { actionFromRow } from "./mappers";
import { ResponseAction } from "./types";

let seeded = false;

function ensureSeeded(db: import("./db").SqliteDb): void {
  if (seeded) return;
  seedIfEmpty(db);
  seeded = true;
}

function writeAudit(
  db: import("./db").SqliteDb,
  category: string,
  action: string,
  actor: string,
  entityType: string,
  entityId: string,
  details: string
): void {
  const id = nextId(db, "audit_logs", "AUD-", 1000);
  db.prepare(
    `INSERT INTO audit_logs (id, timestamp, category, action, actor, entity_type, entity_id, details)
     VALUES (?, ?, ?, ?, ?, ?, ?, ?)`
  ).run(id, isoNow(), category, action, actor, entityType, entityId, details);
}

export class ResponseService {
  static getRecommendedActions(incidentId: string): ResponseAction[] {
    const db = getDb();
    ensureSeeded(db);
    const rows = (
      incidentId && incidentId !== "all"
        ? db
            .prepare("SELECT * FROM response_actions WHERE incident_id = ? ORDER BY requested_at DESC")
            .all(incidentId)
        : db.prepare("SELECT * FROM response_actions ORDER BY requested_at DESC").all()
    ) as Record<string, unknown>[];
    return rows.map(actionFromRow);
  }

  static approveResponseAction(actionId: string, approvedBy: string, decisionNote: string): ResponseAction {
    const db = getDb();
    ensureSeeded(db);
    if (!approvedBy) throw new Error("approvedBy is required — human approval must be attributed");
    const row = db.prepare("SELECT * FROM response_actions WHERE id = ?").get(actionId) as
      | Record<string, unknown>
      | undefined;
    if (!row) throw new Error(`Response action not found: ${actionId}`);
    if (row.status !== "pending") throw new Error(`Action ${actionId} is not pending (current: ${row.status})`);

    const now = isoNow();
    const incidentId = String(row.incident_id);
    const actionType = String(row.action_type);

    db.prepare(
      `UPDATE response_actions
       SET status = 'approved', decided_at = ?, decided_by = ?, decision_note = ?
       WHERE id = ?`
    ).run(now, approvedBy, decisionNote, actionId);

    writeAudit(
      db,
      "response",
      "action_approved",
      approvedBy,
      "response_action",
      actionId,
      `Analyst ${approvedBy} approved simulated ${actionType} for ${incidentId}${decisionNote ? ` — ${decisionNote}` : ""}`
    );

    const incident = db.prepare("SELECT * FROM incidents WHERE id = ?").get(incidentId) as
      | Record<string, unknown>
      | undefined;

    if (actionType === "isolate_endpoint" && incident) {
      const endpointId = String(incident.endpoint_id || "");
      if (endpointId) {
        db.prepare("UPDATE endpoints SET status = 'isolated', last_seen = ? WHERE id = ?").run(now, endpointId);
      }
      if (incident.status !== "resolved") {
        db.prepare("UPDATE incidents SET status = 'contained', updated_at = ? WHERE id = ?").run(now, incidentId);
      }
      writeAudit(
        db,
        "response",
        "action_executed_simulated",
        approvedBy,
        "incident",
        incidentId,
        `Simulated endpoint isolation executed for ${incidentId} (no real systems affected)`
      );
    } else if (actionType === "investigate_account" && incident) {
      if (incident.status === "open") {
        db.prepare("UPDATE incidents SET status = 'investigating', updated_at = ? WHERE id = ?").run(now, incidentId);
      }
      writeAudit(
        db,
        "response",
        "action_executed_simulated",
        approvedBy,
        "incident",
        incidentId,
        `Simulated account investigation initiated for ${incidentId}`
      );
    } else if (actionType === "escalate_incident" && incident) {
      if (incident.status === "open") {
        db.prepare("UPDATE incidents SET status = 'investigating', updated_at = ? WHERE id = ?").run(now, incidentId);
      }
      if (!incident.assignee) {
        db.prepare("UPDATE incidents SET assignee = 'soc-escalation', updated_at = ? WHERE id = ?").run(now, incidentId);
      }
      writeAudit(
        db,
        "response",
        "action_executed_simulated",
        approvedBy,
        "incident",
        incidentId,
        `Simulated escalation completed for ${incidentId}`
      );
    } else if (actionType === "block_ip") {
      writeAudit(
        db,
        "response",
        "action_executed_simulated",
        approvedBy,
        "incident",
        incidentId,
        `Simulated firewall/proxy block applied for ${incidentId} (no real systems affected)`
      );
    }

    const updated = db.prepare("SELECT * FROM response_actions WHERE id = ?").get(actionId) as Record<string, unknown>;
    return actionFromRow(updated);
  }

  static rejectResponseAction(actionId: string, rejectedBy: string, decisionNote: string): ResponseAction {
    const db = getDb();
    ensureSeeded(db);
    if (!rejectedBy) throw new Error("rejectedBy is required — human decision must be attributed");
    const row = db.prepare("SELECT * FROM response_actions WHERE id = ?").get(actionId) as
      | Record<string, unknown>
      | undefined;
    if (!row) throw new Error(`Response action not found: ${actionId}`);
    if (row.status !== "pending") throw new Error(`Action ${actionId} is not pending (current: ${row.status})`);

    const now = isoNow();
    db.prepare(
      `UPDATE response_actions
       SET status = 'rejected', decided_at = ?, decided_by = ?, decision_note = ?
       WHERE id = ?`
    ).run(now, rejectedBy, decisionNote, actionId);
    writeAudit(
      db,
      "response",
      "action_rejected",
      rejectedBy,
      "response_action",
      actionId,
      `Analyst ${rejectedBy} rejected ${row.action_type} for ${row.incident_id}${decisionNote ? ` — ${decisionNote}` : ""}`
    );
    const updated = db.prepare("SELECT * FROM response_actions WHERE id = ?").get(actionId) as Record<string, unknown>;
    return actionFromRow(updated);
  }
}
