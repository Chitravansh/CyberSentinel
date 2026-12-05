import { getDb, nextId, isoNow } from "./db";
import { seedIfEmpty } from "./seed";
import { eventFromRow } from "./mappers";
import { IncidentService } from "./incidentService";
import {
  GraftConfig as ThreatGraftConfig,
  ThreatEngine,
  SecurityEvent as ThreatEngineEvent,
} from "@graft/pypi-cybersentinel-threat-engine_c2x6x4";
import { Endpoint, IngestEventInput, IngestEventResult, SecurityEvent } from "./types";

ThreatGraftConfig.host = process.env.THREAT_ENGINE_HOST || "ws://localhost:8081/ws";
ThreatGraftConfig.stateless = true;

let seeded = false;

function ensureSeeded(db: import("./db").SqliteDb): void {
  if (seeded) return;
  seedIfEmpty(db);
  seeded = true;
}

const EVENT_LABELS: Record<string, string> = {
  brute_force: "Brute-force attack",
  suspicious_outbound: "Suspicious outbound traffic",
  unusual_login: "Unusual login pattern",
  suspicious_process: "Suspicious process execution",
  network_anomaly: "Abnormal network behaviour",
};

export class EventService {
  static getSecurityEvents(limit: number): SecurityEvent[] {
    const db = getDb();
    ensureSeeded(db);
    const capped = Math.max(1, Math.min(500, Math.round(limit || 50)));
    const rows = db
      .prepare("SELECT * FROM security_events ORDER BY timestamp DESC LIMIT ?")
      .all(capped) as Record<string, unknown>[];
    return rows.map(eventFromRow);
  }

  static getSecurityEvent(eventId: string): SecurityEvent {
    const db = getDb();
    ensureSeeded(db);
    const row = db.prepare("SELECT * FROM security_events WHERE id = ?").get(eventId) as
      | Record<string, unknown>
      | undefined;
    if (!row) throw new Error(`Security event not found: ${eventId}`);
    return eventFromRow(row);
  }

  static getEndpoints(): Endpoint[] {
    const db = getDb();
    ensureSeeded(db);
    const rows = db.prepare("SELECT * FROM endpoints ORDER BY hostname").all() as Record<string, unknown>[];
    return rows.map((r) => {
      const e = new Endpoint();
      e.id = String(r.id);
      e.hostname = String(r.hostname);
      e.ip = String(r.ip);
      e.os = String(r.os);
      e.department = String(r.department);
      e.status = String(r.status);
      e.riskLevel = String(r.risk_level);
      e.lastSeen = String(r.last_seen);
      return e;
    });
  }

  /**
   * Full detection pipeline: simulated event -> Graftcode -> Python threat engine
   * -> risk analysis -> SQLite security_events + incident + response actions + audit.
   */
  static async ingestEvent(input: IngestEventInput): Promise<IngestEventResult> {
    const db = getDb();
    ensureSeeded(db);
    if (!input.eventType) throw new Error("eventType is required");

    const endpointRow = input.endpointId
      ? (db.prepare("SELECT * FROM endpoints WHERE id = ?").get(input.endpointId) as
          | Record<string, unknown>
          | undefined)
      : undefined;
    const hostname = endpointRow ? String(endpointRow.hostname) : "";

    const eventId = nextId(db, "security_events", "EVT-", 1000);
    const timestamp = isoNow();

    const securityEvent = new ThreatEngineEvent(
      eventId,
      input.eventType,
      timestamp,
      input.endpointId,
      hostname,
      input.sourceIp,
      input.description,
      input.account || "",
      input.failedAttempts || 0,
      input.elapsedSeconds || 0,
      input.bytesOut || 0,
      input.destinationIp || "",
      input.destinationReputation || "unknown",
      input.loginCountry || "",
      input.baselineCountry || "",
      input.travelMinutes || 0,
      input.processName || "",
      input.parentProcess || "",
      Boolean(input.isEncodedCommand),
      Number(input.dnsVolumeRatio || 0),
      Number(input.suspiciousDomainRatio || 0),
      input.targetCriticality || "medium"
    );

    // Backend-to-backend Graftcode call: Node.js -> Python threat engine
    const analysis = await ThreatEngine.analyzeEvent(securityEvent);
    const indicators = await ThreatEngine.identifyIndicators(securityEvent);

    const riskScore = analysis.get_riskScore() as number;
    const severity = analysis.get_severity() as string;
    const explanation = analysis.get_explanation() as string;
    const mitigation = analysis.get_mitigation() as string;
    const category = analysis.get_category() as string;

    db.prepare(
      `INSERT INTO security_events
         (id, event_type, timestamp, endpoint_id, source_ip, description, raw_payload,
          risk_score, severity, indicators, explanation, mitigation, analyzed, incident_id)
       VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 1, '')`
    ).run(
      eventId,
      input.eventType,
      timestamp,
      input.endpointId,
      input.sourceIp,
      input.description,
      JSON.stringify({ simulated: true, scenario: input.eventType }),
      riskScore,
      severity,
      JSON.stringify(indicators),
      explanation,
      mitigation
    );

    const label = EVENT_LABELS[input.eventType] || input.eventType;
    const incident = IncidentService.createIncident({
      title: `${label}${hostname ? ` on ${hostname}` : ""}`,
      description: `${input.description} — detected by Python threat engine (risk ${riskScore}/100).`,
      severity,
      category,
      riskScore,
      endpointId: input.endpointId,
      sourceEventId: eventId,
    });

    db.prepare("UPDATE security_events SET incident_id = ? WHERE id = ?").run(String(incident.id), eventId);

    const auditId = nextId(db, "audit_logs", "AUD-", 1000);
    db.prepare(
      `INSERT INTO audit_logs (id, timestamp, category, action, actor, entity_type, entity_id, details)
       VALUES (?, ?, 'detection', 'event_analyzed', 'threat-engine', 'security_event', ?, ?)`
    ).run(
      auditId,
      timestamp,
      eventId,
      `Event ${eventId} analyzed via Graftcode by Python threat engine: risk=${riskScore}, severity=${severity}, indicators=${indicators.length} — incident ${incident.id} created`
    );

    const eventRow = db.prepare("SELECT * FROM security_events WHERE id = ?").get(eventId) as Record<
      string,
      unknown
    >;
    const result = new IngestEventResult();
    result.event = eventFromRow(eventRow);
    result.incident = incident;
    result.riskScore = riskScore;
    result.severity = severity;
    result.indicators = indicators;
    result.explanation = explanation;
    result.mitigation = mitigation;
    result.engine = "python-threat-engine";
    return result;
  }
}
