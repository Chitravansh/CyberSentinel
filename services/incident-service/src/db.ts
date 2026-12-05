import { DatabaseSync } from "node:sqlite";
import * as path from "path";
import * as fs from "fs";

export type SqliteDb = DatabaseSync;

let dbInstance: DatabaseSync | null = null;

function initSchema(db: DatabaseSync): void {
  db.exec(`
    CREATE TABLE IF NOT EXISTS endpoints (
      id TEXT PRIMARY KEY,
      hostname TEXT NOT NULL,
      ip TEXT NOT NULL,
      os TEXT NOT NULL,
      department TEXT NOT NULL,
      status TEXT NOT NULL DEFAULT 'online',
      risk_level TEXT NOT NULL DEFAULT 'low',
      last_seen TEXT NOT NULL
    );

    CREATE TABLE IF NOT EXISTS security_events (
      id TEXT PRIMARY KEY,
      event_type TEXT NOT NULL,
      timestamp TEXT NOT NULL,
      endpoint_id TEXT NOT NULL,
      source_ip TEXT NOT NULL,
      description TEXT NOT NULL,
      raw_payload TEXT NOT NULL DEFAULT '{}',
      risk_score INTEGER NOT NULL DEFAULT 0,
      severity TEXT NOT NULL DEFAULT 'low',
      indicators TEXT NOT NULL DEFAULT '[]',
      explanation TEXT NOT NULL DEFAULT '',
      mitigation TEXT NOT NULL DEFAULT '',
      analyzed INTEGER NOT NULL DEFAULT 0,
      incident_id TEXT NOT NULL DEFAULT '',
      FOREIGN KEY (endpoint_id) REFERENCES endpoints(id)
    );

    CREATE TABLE IF NOT EXISTS incidents (
      id TEXT PRIMARY KEY,
      title TEXT NOT NULL,
      description TEXT NOT NULL,
      severity TEXT NOT NULL,
      status TEXT NOT NULL DEFAULT 'open',
      category TEXT NOT NULL,
      risk_score INTEGER NOT NULL DEFAULT 0,
      endpoint_id TEXT NOT NULL DEFAULT '',
      source_event_id TEXT NOT NULL DEFAULT '',
      assignee TEXT NOT NULL DEFAULT '',
      created_at TEXT NOT NULL,
      updated_at TEXT NOT NULL
    );

    CREATE TABLE IF NOT EXISTS audit_logs (
      id TEXT PRIMARY KEY,
      timestamp TEXT NOT NULL,
      category TEXT NOT NULL,
      action TEXT NOT NULL,
      actor TEXT NOT NULL,
      entity_type TEXT NOT NULL,
      entity_id TEXT NOT NULL,
      details TEXT NOT NULL DEFAULT ''
    );

    CREATE TABLE IF NOT EXISTS response_actions (
      id TEXT PRIMARY KEY,
      incident_id TEXT NOT NULL,
      action_type TEXT NOT NULL,
      description TEXT NOT NULL,
      status TEXT NOT NULL DEFAULT 'pending',
      risk_level TEXT NOT NULL DEFAULT 'medium',
      requested_at TEXT NOT NULL,
      decided_at TEXT NOT NULL DEFAULT '',
      decided_by TEXT NOT NULL DEFAULT '',
      decision_note TEXT NOT NULL DEFAULT '',
      FOREIGN KEY (incident_id) REFERENCES incidents(id)
    );

    CREATE TABLE IF NOT EXISTS investigations (
      id TEXT PRIMARY KEY,
      incident_id TEXT NOT NULL DEFAULT '',
      question TEXT NOT NULL,
      answer TEXT NOT NULL,
      tools_used TEXT NOT NULL DEFAULT '[]',
      model TEXT NOT NULL DEFAULT '',
      created_at TEXT NOT NULL
    );

    CREATE TABLE IF NOT EXISTS meta (
      key TEXT PRIMARY KEY,
      value TEXT NOT NULL
    );

    CREATE INDEX IF NOT EXISTS idx_events_timestamp ON security_events(timestamp);
    CREATE INDEX IF NOT EXISTS idx_incidents_created ON incidents(created_at);
    CREATE INDEX IF NOT EXISTS idx_audit_timestamp ON audit_logs(timestamp);
    CREATE INDEX IF NOT EXISTS idx_actions_incident ON response_actions(incident_id);
  `);
}

export function getDb(): DatabaseSync {
  if (dbInstance) return dbInstance;
  const dataDir = process.env.DB_DIR || path.resolve(__dirname, "../data");
  fs.mkdirSync(dataDir, { recursive: true });
  const dbPath = process.env.DB_PATH || path.join(dataDir, "cybersentinel.db");
  const db = new DatabaseSync(dbPath);
  db.exec("PRAGMA journal_mode = WAL");
  db.exec("PRAGMA foreign_keys = ON");
  initSchema(db);
  dbInstance = db;
  return db;
}

export function nextId(db: DatabaseSync, table: string, prefix: string, start: number): string {
  const row = db
    .prepare(`SELECT value FROM meta WHERE key = ?`)
    .get(`${table}_seq`) as { value: string } | undefined;
  let n = row ? parseInt(row.value, 10) : start - 1;
  if (!row) {
    const maxRow = db
      .prepare(`SELECT id FROM ${table} WHERE id LIKE ? ORDER BY LENGTH(id) DESC, id DESC LIMIT 1`)
      .get(`${prefix}%`) as { id: string } | undefined;
    if (maxRow) {
      const parsed = parseInt(maxRow.id.replace(prefix, ""), 10);
      if (!Number.isNaN(parsed)) n = Math.max(n, parsed);
    }
  }
  n += 1;
  db.prepare(`INSERT INTO meta (key, value) VALUES (?, ?)
              ON CONFLICT(key) DO UPDATE SET value = excluded.value`)
    .run(`${table}_seq`, String(n));
  return `${prefix}${n}`;
}

export function isoNow(): string {
  return new Date().toISOString();
}

export function isoHoursAgo(hours: number): string {
  return new Date(Date.now() - hours * 3600 * 1000).toISOString();
}
