import { isoHoursAgo, isoNow, type SqliteDb } from "./db";

type SeedEndpoint = {
  id: string;
  hostname: string;
  ip: string;
  os: string;
  department: string;
  status: string;
  riskLevel: string;
  lastSeen: string;
};

const ENDPOINTS: SeedEndpoint[] = [
  { id: "EP-001", hostname: "WS-014", ip: "10.24.8.14", os: "Windows 11", department: "Finance", status: "online", riskLevel: "high", lastSeen: isoHoursAgo(0.2) },
  { id: "EP-002", hostname: "WS-007", ip: "10.24.8.7", os: "Windows 11", department: "Engineering", status: "online", riskLevel: "medium", lastSeen: isoHoursAgo(0.5) },
  { id: "EP-003", hostname: "WS-022", ip: "10.24.8.22", os: "macOS 15", department: "Design", status: "online", riskLevel: "low", lastSeen: isoHoursAgo(1.1) },
  { id: "EP-004", hostname: "WS-031", ip: "10.24.8.31", os: "Windows 10", department: "HR", status: "online", riskLevel: "low", lastSeen: isoHoursAgo(2.3) },
  { id: "EP-005", hostname: "SRV-APP-01", ip: "10.24.1.10", os: "Ubuntu 24.04", department: "IT", status: "online", riskLevel: "medium", lastSeen: isoHoursAgo(0.1) },
  { id: "EP-006", hostname: "SRV-DB-01", ip: "10.24.1.20", os: "Ubuntu 24.04", department: "IT", status: "online", riskLevel: "low", lastSeen: isoHoursAgo(0.1) },
  { id: "EP-007", hostname: "FW-EDGE-01", ip: "10.24.0.1", os: "FortiOS 7.6", department: "IT", status: "online", riskLevel: "low", lastSeen: isoHoursAgo(0.1) },
  { id: "EP-008", hostname: "VPN-GW-01", ip: "10.24.0.5", os: "Debian 12", department: "IT", status: "online", riskLevel: "medium", lastSeen: isoHoursAgo(0.3) },
  { id: "EP-009", hostname: "WS-019", ip: "10.24.8.19", os: "Windows 11", department: "Sales", status: "offline", riskLevel: "low", lastSeen: isoHoursAgo(19) },
  { id: "EP-010", hostname: "SRV-FILE-01", ip: "10.24.1.30", os: "Windows Server 2022", department: "IT", status: "online", riskLevel: "low", lastSeen: isoHoursAgo(0.6) },
];

interface SeedEvent {
  id: string;
  eventType: string;
  hoursAgo: number;
  endpointId: string;
  sourceIp: string;
  description: string;
  riskScore: number;
  severity: string;
  indicators: string[];
  explanation: string;
  mitigation: string;
  incidentId: string;
}

const EVENTS: SeedEvent[] = [
  {
    id: "EVT-1001", eventType: "brute_force", hoursAgo: 30, endpointId: "EP-001", sourceIp: "185.220.101.44",
    description: "47 failed SSH/RDP login attempts from a single IP within 4 minutes",
    riskScore: 92, severity: "critical",
    indicators: ["47 failed logins in 240s", "Source IP in Tor exit-node list", "Targeting finance workstation", "Single account targeted: j.martin"],
    explanation: "High-volume credential guessing against a single account on a finance endpoint, originating from a known anonymization network. Velocity and source reputation together indicate an active brute-force attack.",
    mitigation: "Isolate endpoint WS-014, block source IP 185.220.101.44 at the edge firewall, force-reset credentials for j.martin and enable MFA lockout policy.",
    incidentId: "INC-1001",
  },
  {
    id: "EVT-1002", eventType: "suspicious_outbound", hoursAgo: 28, endpointId: "EP-005", sourceIp: "10.24.1.10",
    description: "Sustained 42 Mbps outbound transfer to unrecognized ASN during maintenance window",
    riskScore: 74, severity: "high",
    indicators: ["42 Mbps sustained egress", "Destination ASN not in allowlist", "Transfer outside change window", "DNS queries to newly-registered domain"],
    explanation: "Application server initiated a large, sustained outbound transfer to an untrusted network range outside any approved maintenance activity — consistent with data staging or exfiltration.",
    mitigation: "Block destination domain and IP at DNS/proxy, capture PCAP on the server NIC, validate recent deployments and account activity on SRV-APP-01.",
    incidentId: "INC-1002",
  },
  {
    id: "EVT-1003", eventType: "unusual_login", hoursAgo: 26, endpointId: "EP-004", sourceIp: "45.155.205.100",
    description: "Successful login from geographically impossible location (Warsaw → Singapore in 38 minutes)",
    riskScore: 68, severity: "high",
    indicators: ["Impossible travel: Warsaw → Singapore", "New device fingerprint", "Login at 03:12 local time", "No VPN session recorded"],
    explanation: "A valid session was established from a location the user could not physically reach in the elapsed time, from a device never seen before, without a corresponding VPN session — strong account-compromise signal.",
    mitigation: "Revoke active sessions for the account, require password reset with MFA re-enrollment, investigate mailbox rules and recent permission grants.",
    incidentId: "INC-1003",
  },
  {
    id: "EVT-1004", eventType: "suspicious_process", hoursAgo: 24, endpointId: "EP-002", sourceIp: "10.24.8.7",
    description: "PowerShell spawned by WinWord with encoded command and child cmd.exe",
    riskScore: 81, severity: "critical",
    indicators: ["WinWord → powershell.exe chain", "Base64-encoded -EncodedCommand", "Child cmd.exe spawned", "Execution from %TEMP% directory"],
    explanation: "A document editor spawned an encoded PowerShell payload that dropped a command shell — a classic macro-based initial-access technique (T1059.001/T1204).",
    mitigation: "Isolate WS-007, quarantine the parent document, collect powershell operational log and Prefetch, block macro execution via GPO for the department.",
    incidentId: "INC-1004",
  },
  {
    id: "EVT-1005", eventType: "network_anomaly", hoursAgo: 22, endpointId: "EP-008", sourceIp: "10.24.0.5",
    description: "312% increase in DNS query volume with 61% to low-reputation domains",
    riskScore: 57, severity: "medium",
    indicators: ["DNS volume 4.1x baseline", "61% queries to low-reputation domains", "Regular 60s beacon interval", "TXT-record queries to rare domains"],
    explanation: "DNS traffic deviates sharply from the endpoint baseline with beacon-like periodicity and a high share of suspicious domains — possible command-and-control tunneling.",
    mitigation: "Enable DNS query logging on the gateway, block the top offending domains, run endpoint AV scan on VPN-GW-01 and review active sessions.",
    incidentId: "INC-1005",
  },
  {
    id: "EVT-1006", eventType: "brute_force", hoursAgo: 20, endpointId: "EP-006", sourceIp: "91.240.118.172",
    description: "19 failed PostgreSQL authentication attempts from a single host",
    riskScore: 63, severity: "medium",
    indicators: ["19 failed DB logins in 90s", "Source outside corporate ranges", "Targeting postgres superuser"],
    explanation: "Automated credential testing against the database service from an external host. Lower volume than a full brute-force, but targeted at a privileged account.",
    mitigation: "Restrict PostgreSQL port to application subnets, lock the postgres account pending review, enable fail2ban on SRV-DB-01.",
    incidentId: "INC-1006",
  },
  {
    id: "EVT-1007", eventType: "suspicious_process", hoursAgo: 17, endpointId: "EP-003", sourceIp: "10.24.8.22",
    description: "Unsigned binary with random name autorun from user Startup folder",
    riskScore: 44, severity: "medium",
    indicators: ["Unsigned binary", "Random 16-char filename", "Startup folder persistence", "No corresponding software install"],
    explanation: "Persistence mechanism installed outside the software inventory — could be a test tool or early-stage implant; requires analyst triage.",
    mitigation: "Submit the binary for AV/andbox scan, remove the Startup entry after forensic copy, review recent downloads on WS-022.",
    incidentId: "INC-1007",
  },
  {
    id: "EVT-1008", eventType: "unusual_login", hoursAgo: 14, endpointId: "EP-007", sourceIp: "10.24.0.1",
    description: "Admin portal login from unfamiliar ASN at unusual hour (02:47 UTC)",
    riskScore: 35, severity: "low",
    indicators: ["Login at 02:47 UTC", "Unfamiliar ASN", "Correct MFA challenge"],
    explanation: "Successful login with valid MFA from a new network. Possible travel or contractor activity; low confidence of compromise.",
    mitigation: "Notify the admin of the login, confirm legitimacy with the user, add the ASN to the watchlist if unrecognized.",
    incidentId: "INC-1008",
  },
  {
    id: "EVT-1009", eventType: "network_anomaly", hoursAgo: 9, endpointId: "EP-010", sourceIp: "10.24.1.30",
    description: "SMB session established with file server from a workstation outside working hours",
    riskScore: 28, severity: "low",
    indicators: ["SMB at 23:10 local", "Single large file read", "User normally inactive at this hour"],
    explanation: "Off-hours file access that deviates mildly from the user baseline. May be legitimate after-hours work.",
    mitigation: "Confirm with the file owner whether the access was expected; keep on 7-day watchlist.",
    incidentId: "INC-1009",
  },
  {
    id: "EVT-1010", eventType: "suspicious_outbound", hoursAgo: 5, endpointId: "EP-002", sourceIp: "10.24.8.7",
    description: "Short-lived connection to pastebin-style host (blocked by proxy)",
    riskScore: 52, severity: "medium",
    indicators: ["Destination in paste-site category", "Connection terminated by proxy", "Referenced by recent email attachment"],
    explanation: "Endpoint attempted to reach a paste site often used for payload retrieval; the proxy blocked it, but the user-action chain warrants review.",
    mitigation: "Inspect the originating email attachment, run EDR scan on WS-007, block the category at the proxy for non-IT groups.",
    incidentId: "INC-1010",
  },
  {
    id: "EVT-1011", eventType: "brute_force", hoursAgo: 3, endpointId: "EP-005", sourceIp: "185.220.101.44",
    description: "12 failed SSH attempts against application server from previously blocked range",
    riskScore: 71, severity: "high",
    indicators: ["Repeat offender IP", "12 failures in 60s", "SSH on non-standard port"],
    explanation: "The same infrastructure used in INC-1001 is now probing the application server — likely a coordinated campaign.",
    mitigation: "Extend the IP block range, enable SSH key-only auth, correlate all activity from 185.220.101.0/24.",
    incidentId: "INC-1011",
  },
  {
    id: "EVT-1012", eventType: "unusual_login", hoursAgo: 1.5, endpointId: "EP-001", sourceIp: "10.24.8.14",
    description: "Rapid account lockout cycles observed on finance SSO after credential reset",
    riskScore: 49, severity: "medium",
    indicators: ["3 lockouts in 20 min", "Same account as INC-1001", "Attempts from internal IP"],
    explanation: "Post-reset lockouts from an internal address suggest either an attacker with a cached password or a user mistyping repeatedly.",
    mitigation: "Verify with j.martin that the attempts are theirs, check for lingering sessions from INC-1001, consider temporary account disable.",
    incidentId: "INC-1012",
  },
];

interface SeedIncident {
  id: string;
  title: string;
  description: string;
  severity: string;
  status: string;
  category: string;
  riskScore: number;
  endpointId: string;
  sourceEventId: string;
  assignee: string;
  hoursAgo: number;
}

const INCIDENTS: SeedIncident[] = [
  { id: "INC-1001", title: "Brute-force attack against finance workstation WS-014", description: EVENTS[0].description, severity: "critical", status: "investigating", category: "brute_force", riskScore: 92, endpointId: "EP-001", sourceEventId: "EVT-1001", assignee: "a.patel", hoursAgo: 30 },
  { id: "INC-1002", title: "Suspected data exfiltration from SRV-APP-01", description: EVENTS[1].description, severity: "high", status: "open", category: "suspicious_outbound", riskScore: 74, endpointId: "EP-005", sourceEventId: "EVT-1002", assignee: "", hoursAgo: 28 },
  { id: "INC-1003", title: "Impossible travel login on HR account", description: EVENTS[2].description, severity: "high", status: "investigating", category: "unusual_login", riskScore: 68, endpointId: "EP-004", sourceEventId: "EVT-1003", assignee: "r.chen", hoursAgo: 26 },
  { id: "INC-1004", title: "Macro payload execution on WS-007", description: EVENTS[3].description, severity: "critical", status: "contained", category: "suspicious_process", riskScore: 81, endpointId: "EP-002", sourceEventId: "EVT-1004", assignee: "a.patel", hoursAgo: 24 },
  { id: "INC-1005", title: "DNS beaconing pattern from VPN gateway", description: EVENTS[4].description, severity: "medium", status: "open", category: "network_anomaly", riskScore: 57, endpointId: "EP-008", sourceEventId: "EVT-1005", assignee: "", hoursAgo: 22 },
  { id: "INC-1006", title: "PostgreSQL credential probing on SRV-DB-01", description: EVENTS[5].description, severity: "medium", status: "resolved", category: "brute_force", riskScore: 63, endpointId: "EP-006", sourceEventId: "EVT-1006", assignee: "m.oyelaran", hoursAgo: 20 },
  { id: "INC-1007", title: "Unknown persistence entry on WS-022", description: EVENTS[6].description, severity: "medium", status: "open", category: "suspicious_process", riskScore: 44, endpointId: "EP-003", sourceEventId: "EVT-1007", assignee: "", hoursAgo: 17 },
  { id: "INC-1008", title: "Unusual admin login on edge firewall", description: EVENTS[7].description, severity: "low", status: "resolved", category: "unusual_login", riskScore: 35, endpointId: "EP-007", sourceEventId: "EVT-1008", assignee: "r.chen", hoursAgo: 14 },
  { id: "INC-1009", title: "Off-hours SMB access to file server", description: EVENTS[8].description, severity: "low", status: "resolved", category: "network_anomaly", riskScore: 28, endpointId: "EP-010", sourceEventId: "EVT-1009", assignee: "m.oyelaran", hoursAgo: 9 },
  { id: "INC-1010", title: "Blocked paste-site fetch from engineering laptop", description: EVENTS[9].description, severity: "medium", status: "open", category: "suspicious_outbound", riskScore: 52, endpointId: "EP-002", sourceEventId: "EVT-1010", assignee: "", hoursAgo: 5 },
  { id: "INC-1011", title: "Repeat SSH brute-force against SRV-APP-01", description: EVENTS[10].description, severity: "high", status: "open", category: "brute_force", riskScore: 71, endpointId: "EP-005", sourceEventId: "EVT-1011", assignee: "", hoursAgo: 3 },
  { id: "INC-1012", title: "SSO lockout cycles on previously targeted account", description: EVENTS[11].description, severity: "medium", status: "open", category: "unusual_login", riskScore: 49, endpointId: "EP-001", sourceEventId: "EVT-1012", assignee: "", hoursAgo: 1.5 },
];

interface SeedAction {
  id: string;
  incidentId: string;
  actionType: string;
  description: string;
  status: string;
  riskLevel: string;
  hoursAgo: number;
  decidedBy: string;
  decidedAtHoursAgo: number;
}

const ACTIONS: SeedAction[] = [
  { id: "ACT-5001", incidentId: "INC-1001", actionType: "isolate_endpoint", description: "Isolate endpoint WS-014 from the network while credentials are reset", status: "pending", riskLevel: "high", hoursAgo: 29, decidedBy: "", decidedAtHoursAgo: 0 },
  { id: "ACT-5002", incidentId: "INC-1001", actionType: "block_ip", description: "Block source IP 185.220.101.44 at the edge firewall", status: "pending", riskLevel: "medium", hoursAgo: 29, decidedBy: "", decidedAtHoursAgo: 0 },
  { id: "ACT-5003", incidentId: "INC-1002", actionType: "block_ip", description: "Block destination domain and IP involved in the outbound transfer", status: "pending", riskLevel: "medium", hoursAgo: 27, decidedBy: "", decidedAtHoursAgo: 0 },
  { id: "ACT-5004", incidentId: "INC-1003", actionType: "investigate_account", description: "Revoke sessions and investigate the compromised HR account", status: "pending", riskLevel: "high", hoursAgo: 25, decidedBy: "", decidedAtHoursAgo: 0 },
  { id: "ACT-5005", incidentId: "INC-1004", actionType: "isolate_endpoint", description: "Isolate WS-007 and quarantine the malicious document", status: "approved", riskLevel: "high", hoursAgo: 23, decidedBy: "a.patel", decidedAtHoursAgo: 22.5 },
  { id: "ACT-5006", incidentId: "INC-1005", actionType: "escalate_incident", description: "Escalate to network security team for DNS sinkholing", status: "pending", riskLevel: "medium", hoursAgo: 21, decidedBy: "", decidedAtHoursAgo: 0 },
  { id: "ACT-5007", incidentId: "INC-1007", actionType: "investigate_account", description: "Collect forensic image and investigate the user session on WS-022", status: "pending", riskLevel: "medium", hoursAgo: 16, decidedBy: "", decidedAtHoursAgo: 0 },
  { id: "ACT-5008", incidentId: "INC-1011", actionType: "block_ip", description: "Extend block to 185.220.101.0/24 and enforce SSH key-only auth", status: "pending", riskLevel: "high", hoursAgo: 2.5, decidedBy: "", decidedAtHoursAgo: 0 },
];

export function seedIfEmpty(db: SqliteDb): void {
  const count = (db.prepare("SELECT COUNT(*) AS c FROM incidents").get() as { c: number }).c;
  if (count > 0) return;

  const insertEndpoint = db.prepare(`
    INSERT INTO endpoints (id, hostname, ip, os, department, status, risk_level, last_seen)
    VALUES (@id, @hostname, @ip, @os, @department, @status, @riskLevel, @lastSeen)
  `);
  const insertEvent = db.prepare(`
    INSERT INTO security_events
      (id, event_type, timestamp, endpoint_id, source_ip, description, raw_payload,
       risk_score, severity, indicators, explanation, mitigation, analyzed, incident_id)
    VALUES
      (@id, @eventType, @timestamp, @endpointId, @sourceIp, @description, @rawPayload,
       @riskScore, @severity, @indicators, @explanation, @mitigation, 1, @incidentId)
  `);
  const insertIncident = db.prepare(`
    INSERT INTO incidents
      (id, title, description, severity, status, category, risk_score,
       endpoint_id, source_event_id, assignee, created_at, updated_at)
    VALUES
      (@id, @title, @description, @severity, @status, @category, @riskScore,
       @endpointId, @sourceEventId, @assignee, @createdAt, @updatedAt)
  `);
  const insertAudit = db.prepare(`
    INSERT INTO audit_logs (id, timestamp, category, action, actor, entity_type, entity_id, details)
    VALUES (@id, @timestamp, @category, @action, @actor, @entityType, @entityId, @details)
  `);
  const insertAction = db.prepare(`
    INSERT INTO response_actions
      (id, incident_id, action_type, description, status, risk_level,
       requested_at, decided_at, decided_by, decision_note)
    VALUES
      (@id, @incidentId, @actionType, @description, @status, @riskLevel,
       @requestedAt, @decidedAt, @decidedBy, @decisionNote)
  `);
  const insertInvestigation = db.prepare(`
    INSERT INTO investigations (id, incident_id, question, answer, tools_used, model, created_at)
    VALUES (@id, @incidentId, @question, @answer, @toolsUsed, @model, @createdAt)
  `);
  const setSeq = db.prepare(`
    INSERT INTO meta (key, value) VALUES (?, ?)
    ON CONFLICT(key) DO UPDATE SET value = excluded.value
  `);

  db.exec("BEGIN");
  try {
    for (const ep of ENDPOINTS) insertEndpoint.run(ep);

    for (const { hoursAgo, ...inc } of INCIDENTS) {
      const createdAt = isoHoursAgo(hoursAgo);
      insertIncident.run({ ...inc, createdAt, updatedAt: createdAt });
      insertAudit.run({
        id: `AUD-${inc.id.slice(4)}`,
        timestamp: createdAt,
        category: "incident",
        action: "incident_created",
        actor: "threat-engine",
        entityType: "incident",
        entityId: inc.id,
        details: `Incident ${inc.id} created from ${inc.sourceEventId} (severity=${inc.severity}, risk=${inc.riskScore})`,
      });
    }

    for (const { hoursAgo, ...ev } of EVENTS) {
      insertEvent.run({
        ...ev,
        timestamp: isoHoursAgo(hoursAgo),
        rawPayload: JSON.stringify({ simulated: true, scenario: ev.eventType }),
        indicators: JSON.stringify(ev.indicators),
      });
    }

    let auditSeq = 0;
    for (const { hoursAgo, decidedAtHoursAgo, ...act } of ACTIONS) {
      const requestedAt = isoHoursAgo(hoursAgo);
      const decidedAt = decidedAtHoursAgo > 0 ? isoHoursAgo(decidedAtHoursAgo) : "";
      insertAction.run({
        ...act,
        requestedAt,
        decidedAt,
        decisionNote: act.status === "approved" ? "Approved during analyst shift review" : "",
      });
      auditSeq += 1;
      insertAudit.run({
        id: `AUD-9${String(auditSeq).padStart(3, "0")}`,
        timestamp: requestedAt,
        category: "response",
        action: "action_requested",
        actor: "system",
        entityType: "response_action",
        entityId: act.id,
        details: `${act.actionType} recommended for ${act.incidentId}: ${act.description}`,
      });
      if (act.status === "approved") {
        auditSeq += 1;
        insertAudit.run({
          id: `AUD-9${String(auditSeq).padStart(3, "0")}`,
          timestamp: decidedAt,
          category: "response",
          action: "action_approved",
          actor: act.decidedBy,
          entityType: "response_action",
          entityId: act.id,
          details: `Analyst ${act.decidedBy} approved simulated ${act.actionType} for ${act.incidentId}`,
        });
      }
    }

    insertInvestigation.run({
      id: "INV-3001",
      incidentId: "INC-1004",
      question: "Summarize the macro payload incident on WS-007",
      answer:
        "INC-1004 (critical, risk 81) was created after WinWord on WS-007 spawned an encoded PowerShell payload that launched cmd.exe from %TEMP% — a macro-based initial access chain (T1059.001). The endpoint was isolated after analyst approval (ACT-5005). Recommended next steps: quarantine the parent document, collect the PowerShell operational log, and enforce macro restrictions via GPO for the Engineering department.",
      toolsUsed: JSON.stringify(["getIncident", "getSecurityEvents", "getRecommendedActions"]),
      model: "gemini-2.0-flash",
      createdAt: isoHoursAgo(22),
    });

    for (let h = 6; h >= 1; h--) {
      insertAudit.run({
        id: `AUD-8${String(h).padStart(3, "0")}`,
        timestamp: isoHoursAgo(h * 2),
        category: "monitoring",
        action: "watchlist_updated",
        actor: "system",
        entityType: "watchlist",
        entityId: "global",
        details: `Scheduled watchlist refresh completed (${h * 3} indicators evaluated)`,
      });
    }

    const syncSeq = (table: string, prefix: string) => {
      const maxRow = db
        .prepare(`SELECT id FROM ${table} WHERE id LIKE ? ORDER BY LENGTH(id) DESC, id DESC LIMIT 1`)
        .get(`${prefix}%`) as { id: string } | undefined;
      const n = maxRow ? parseInt(maxRow.id.replace(prefix, ""), 10) : 0;
      setSeq.run(`${table}_seq`, String(Number.isNaN(n) ? 0 : n));
    };
    syncSeq("incidents", "INC-");
    syncSeq("security_events", "EVT-");
    syncSeq("response_actions", "ACT-");
    syncSeq("investigations", "INV-");
    syncSeq("endpoints", "EP-");
    syncSeq("audit_logs", "AUD-");
    db.exec("COMMIT");
  } catch (err) {
    db.exec("ROLLBACK");
    throw err;
  }
  void isoNow;
}
