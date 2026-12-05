import { getDb } from "./db";
import { seedIfEmpty } from "./seed";
import { eventFromRow } from "./mappers";
import {
  DashboardStats,
  EndpointOverview,
  SeverityCount,
  TimelinePoint,
} from "./types";

let seeded = false;

function ensureSeeded(db: import("./db").SqliteDb): void {
  if (seeded) return;
  seedIfEmpty(db);
  seeded = true;
}

function buildDashboardStats(db: import("./db").SqliteDb): DashboardStats {
  const bySeverity = db
      .prepare("SELECT severity, COUNT(*) AS c FROM incidents GROUP BY severity")
      .all() as { severity: string; c: number }[];
    const counts: Record<string, number> = { critical: 0, high: 0, medium: 0, low: 0 };
    let totalIncidents = 0;
    for (const row of bySeverity) {
      counts[row.severity] = row.c;
      totalIncidents += row.c;
    }
    const resolved = Number(
      (db.prepare("SELECT COUNT(*) AS c FROM incidents WHERE status = 'resolved'").get() as { c: number }).c
    );
    const openIncidents = Number(
      (db.prepare("SELECT COUNT(*) AS c FROM incidents WHERE status != 'resolved'").get() as { c: number }).c
    );
    const totalEvents = Number(
      (db.prepare("SELECT COUNT(*) AS c FROM security_events").get() as { c: number }).c
    );
    const analyzedEvents = Number(
      (db.prepare("SELECT COUNT(*) AS c FROM security_events WHERE analyzed = 1").get() as { c: number }).c
    );
    const avgRow = db.prepare("SELECT AVG(risk_score) AS a FROM security_events").get() as {
      a: number | null;
    };
    const pendingActions = Number(
      (db.prepare("SELECT COUNT(*) AS c FROM response_actions WHERE status = 'pending'").get() as { c: number }).c
    );

    const dates: string[] = [];
    for (let i = 6; i >= 0; i--) {
      dates.push(new Date(Date.now() - i * 24 * 3600 * 1000).toISOString().slice(0, 10));
    }
    const buckets: Record<string, { total: number; critical: number; high: number; medium: number; low: number }> = {};
    for (const d of dates) buckets[d] = { total: 0, critical: 0, high: 0, medium: 0, low: 0 };
    const incidentRows = db.prepare("SELECT severity, created_at FROM incidents").all() as {
      severity: string;
      created_at: string;
    }[];
    for (const row of incidentRows) {
      const day = row.created_at.slice(0, 10);
      if (!buckets[day]) continue;
      buckets[day].total += 1;
      if (row.severity === "critical") buckets[day].critical += 1;
      else if (row.severity === "high") buckets[day].high += 1;
      else if (row.severity === "medium") buckets[day].medium += 1;
      else if (row.severity === "low") buckets[day].low += 1;
    }
    const timeline: TimelinePoint[] = dates.map((d) => {
      const t = new TimelinePoint();
      t.date = d;
      t.total = buckets[d].total;
      t.critical = buckets[d].critical;
      t.high = buckets[d].high;
      t.medium = buckets[d].medium;
      t.low = buckets[d].low;
      return t;
    });

    const severityDistribution: SeverityCount[] = [
      { severity: "critical", count: counts.critical },
      { severity: "high", count: counts.high },
      { severity: "medium", count: counts.medium },
      { severity: "low", count: counts.low },
    ].map((s) => {
      const sc = new SeverityCount();
      sc.severity = s.severity;
      sc.count = s.count;
      return sc;
    });

    const recentRows = db
      .prepare("SELECT * FROM security_events ORDER BY timestamp DESC LIMIT 8")
      .all() as Record<string, unknown>[];
    const recentEvents = recentRows.map(eventFromRow);

    const epRows = db.prepare("SELECT status, risk_level FROM endpoints").all() as {
      status: string;
      risk_level: string;
    }[];
    const endpoints = new EndpointOverview();
    endpoints.total = epRows.length;
    endpoints.online = epRows.filter((e) => e.status === "online").length;
    endpoints.isolated = epRows.filter((e) => e.status === "isolated").length;
    endpoints.offline = epRows.filter((e) => e.status === "offline").length;
    endpoints.atRisk = epRows.filter((e) => e.risk_level === "high" || e.risk_level === "critical").length;

    const stats = new DashboardStats();
    stats.totalIncidents = totalIncidents;
    stats.critical = counts.critical;
    stats.high = counts.high;
    stats.medium = counts.medium;
    stats.low = counts.low;
    stats.resolved = resolved;
    stats.openIncidents = openIncidents;
    stats.totalEvents = totalEvents;
    stats.analyzedEvents = analyzedEvents;
    stats.avgRiskScore = avgRow.a === null ? 0 : Math.round(avgRow.a * 10) / 10;
    stats.pendingActions = pendingActions;
    stats.timeline = timeline;
    stats.severityDistribution = severityDistribution;
    stats.recentEvents = recentEvents;
    stats.endpoints = endpoints;
    return stats;
}

export class DashboardService {
  static getDashboardStats(): DashboardStats {
    const db = getDb();
    ensureSeeded(db);
    return buildDashboardStats(db);
  }
}
