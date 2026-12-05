
import { useState, useEffect } from "react";
import { events, dashboard } from "../graft/services";

interface SeverityCount {
  severity: string;
  count: number;
}

interface TimelinePoint {
  date: string;
  total: number;
  critical: number;
  high: number;
  medium: number;
  low: number;
}

interface DashboardData {
  stats: {
    totalIncidents: number;
    critical: number;
    high: number;
    medium: number;
    low: number;
    resolved: number;
    openIncidents: number;
    avgRiskScore: number;
  };
  endpoints: {
    id: string;
    hostname: string;
    ip: string;
    os: string;
    department: string;
    status: string;
    riskLevel: string;
    lastSeen: string;
  }[];
  recentEvents: {
    id: string;
    eventType: string;
    severity: string;
    riskScore: number;
  }[];
  severityDistribution: SeverityCount[];
  timeline: TimelinePoint[];
  pendingActions: {
    id: string;
    actionType: string;
    description: string;
    riskLevel: string;
    status: string;
  }[];
}

export function useDashboard() {
  const [data, setData] = useState<DashboardData | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    async function loadDashboard() {
      try {
        setLoading(true);
        setError(null);

        const [
          endpoints,
          recentEvents,
          dashboardResult,
          actionsResult,
        ] = await Promise.all([
          events.getEndpoints(),
          events.getSecurityEvents(8),
          dashboard.getDashboardStats(),
          dashboard.getRecommendedActions("all"),
        ]);

        const bySeverity: SeverityCount[] =
          dashboardResult.severityDistribution ?? [];

        const dates: string[] = [];

        for (let i = 6; i >= 0; i--) {
          dates.push(
            new Date(Date.now() - i * 24 * 3600 * 1000)
              .toISOString()
              .slice(0, 10)
          );
        }

        const buckets: Record<string, TimelinePoint> = {};

        for (const date of dates) {
          buckets[date] = {
            date,
            total: 0,
            critical: 0,
            high: 0,
            medium: 0,
            low: 0,
          };
        }

        const incidentRows = dashboardResult.timeline ?? [];

        for (const row of incidentRows) {
          const date = row.date;
          if (buckets[date]) {
            buckets[date].total += 1;
          }
        }

        const timeline: TimelinePoint[] = dates.map(
          (date) => buckets[date]
        );

        setData({
          stats: dashboardResult,
          endpoints,
          recentEvents: Array.isArray(recentEvents)
            ? recentEvents
            : recentEvents.events ?? [],
          severityDistribution: bySeverity,
          timeline,
          pendingActions: actionsResult,
        });
      } catch (err) {
        setError(
          err instanceof Error
            ? err.message
            : "Failed to load dashboard"
        );
        console.error("Dashboard load error:", err);
      } finally {
        setLoading(false);
      }
    }

    loadDashboard();
  }, []);

  return { data, loading, error };
}

export function DashboardPage() {
  const { data, loading, error } = useDashboard();

  if (loading) return <div>Loading dashboard...</div>;
  if (error) return <div className="error">Error: {error}</div>;
  if (!data) return <div>No dashboard data available.</div>;

  const {
    stats,
    endpoints,
    recentEvents,
    timeline,
    pendingActions,
  } = data;

  return (
    <div className="dashboard-page">
      <header className="page-header">
        <h1>CyberSentinel Dashboard</h1>
        <p>Security Operations Center</p>
      </header>

      <section className="stats-grid">
        <div className="stat-card">
          <h3>Total Incidents</h3>
          <div className="stat-value">{stats.totalIncidents}</div>
        </div>

        <div className="stat-card">
          <h3>Critical</h3>
          <div className="stat-value CriticalColor">{stats.critical}</div>
        </div>

        <div className="stat-card">
          <h3>High</h3>
          <div className="stat-value">{stats.high}</div>
        </div>

        <div className="stat-card">
          <h3>Medium</h3>
          <div className="stat-value">{stats.medium}</div>
        </div>

        <div className="stat-card">
          <h3>Low</h3>
          <div className="stat-value">{stats.low}</div>
        </div>

        <div className="stat-card">
          <h3>Resolved</h3>
          <div className="stat-value">{stats.resolved}</div>
        </div>
      </section>

      <section className="endpoints-section">
        <h2>Endpoints</h2>
        <div className="endpoints-list">
          {endpoints.map((ep) => (
            <div key={ep.id} className="endpoint-item">
              <span className="endpoint-hostname">{ep.hostname}</span>
              <span className={`endpoint-status status-${ep.status}`}>
                {ep.status}
              </span>
              <span className="endpoint-risk">{ep.riskLevel}</span>
            </div>
          ))}
        </div>
      </section>

      <section className="events-section">
        <h2>Recent Security Events</h2>
        <div className="events-list">
          {recentEvents.map((evt) => (
            <div key={evt.id} className="event-item">
              <span className="event-type">
                {EVENT_LABELS[evt.eventType] || evt.eventType}
              </span>
              <span className="event-severity">{evt.severity}</span>
              <span className="event-riskScore">
                Risk: {evt.riskScore}
              </span>
            </div>
          ))}
        </div>
      </section>

      {timeline.length > 0 && (
        <section className="timeline-section">
          <h2>Incident Timeline</h2>
          <div className="timeline-chart">
            {timeline.map((tp) => (
              <div key={tp.date} className="timeline-point">
                <span className="date">{tp.date}</span>
                <span className="height">{tp.total}</span>
              </div>
            ))}
          </div>
        </section>
      )}

      <section className="actions-section">
        <h2>Pending Response Actions</h2>

        {pendingActions.length === 0 ? (
          <p>No pending actions</p>
        ) : (
          <ul>
            {pendingActions.map((action) => (
              <li key={action.id} className="action-item">
                <span className="action-type">{action.actionType}</span>
                <span className="action-description">
                  {action.description}
                </span>
                <span className="action-risk">{action.riskLevel}</span>
              </li>
            ))}
          </ul>
        )}
      </section>
    </div>
  );
}

const EVENT_LABELS: Record<string, string> = {
  brute_force: "Brute-force attack",
  suspicious_outbound: "Suspicious outbound traffic",
  unusual_login: "Unusual login pattern",
  suspicious_process: "Suspicious process execution",
  network_anomaly: "Abnormal network behaviour",
};
