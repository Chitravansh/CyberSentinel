import { getDb } from "./db";
import { seedIfEmpty } from "./seed";
import { AuditLog, Investigation } from "./types";

let seeded = false;

function ensureSeeded(db: import("./db").SqliteDb): void {
  if (seeded) return;
  seedIfEmpty(db);
  seeded = true;
}

export class AuditService {
  static getAuditLogs(limit: number, category: string): AuditLog[] {
    const db = getDb();
    ensureSeeded(db);
    const capped = Math.max(1, Math.min(500, Math.round(limit || 100)));
    const rows = (
      category && category !== "all"
        ? db
            .prepare(
              "SELECT * FROM audit_logs WHERE category = ? ORDER BY timestamp DESC, id DESC LIMIT ?"
            )
            .all(category, capped)
        : db
            .prepare("SELECT * FROM audit_logs ORDER BY timestamp DESC, id DESC LIMIT ?")
            .all(capped)
    ) as Record<string, unknown>[];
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

  static getInvestigations(limit: number): Investigation[] {
    const db = getDb();
    ensureSeeded(db);
    const capped = Math.max(1, Math.min(100, Math.round(limit || 20)));
    const rows = db
      .prepare("SELECT * FROM investigations ORDER BY created_at DESC LIMIT ?")
      .all(capped) as Record<string, unknown>[];
    return rows.map((r) => {
      let tools: string[] = [];
      try {
        const parsed = JSON.parse(String(r.tools_used));
        tools = Array.isArray(parsed) ? parsed.map(String) : [];
      } catch {
        tools = [];
      }
      const inv = new Investigation();
      inv.id = String(r.id);
      inv.incidentId = String(r.incident_id);
      inv.question = String(r.question);
      inv.answer = String(r.answer);
      inv.toolsUsed = tools;
      inv.model = String(r.model);
      inv.createdAt = String(r.created_at);
      return inv;
    });
  }
}
