/* Reusable gateway smoke test: consumer -> Graftcode WS -> Node incident service
   (which itself calls the Python threat engine over Graftcode).
   Requires: node gateway on ws://localhost:8080/ws, python gateway on ws://localhost:8081/ws. */
const {
  GraftConfig,
  IncidentService,
  EventService,
  DashboardService,
  ResponseService,
  AuditService,
  CreateIncidentInput,
  IngestEventInput,
} = require("@graft/npm-cybersentinel-incident-service");

GraftConfig.host = process.env.INCIDENT_SERVICE_HOST || "ws://localhost:8080/ws";
GraftConfig.stateless = true;

async function main() {
  const stats = await DashboardService.getDashboardStats();
  console.log(
    "[1] dashboard total:",
    stats.get_totalIncidents(),
    "open:",
    stats.get_openIncidents(),
    "pendingActions:",
    stats.get_pendingActions()
  );

  const timeline = await stats.get_timeline();
  console.log("[2] timeline items:", timeline.length, "first date:", timeline[0]?.get_date?.() ?? timeline[0]?.date);

  const severityDist = await stats.get_severityDistribution();
  console.log("[3] severityDistribution:", severityDist.length, "critical count:", severityDist[0]?.get_count?.() ?? severityDist[0]?.count);

  const endpoints = await EventService.getEndpoints();
  console.log("[4] endpoints:", endpoints.length, "first:", endpoints[0]?.get_hostname?.());

  const events = await EventService.getSecurityEvents(3);
  console.log("[5] recent events:", events.length, "first:", events[0]?.get_eventType?.(), events[0]?.get_id?.());

  const input = new IngestEventInput();
  input.eventType = "brute_force";
  input.endpointId = "EP-001";
  input.sourceIp = "185.220.101.77";
  input.description = "Simulated gateway smoke: 55 failed logins in 200s";
  input.account = "a.reviewer";
  input.failedAttempts = 55;
  input.elapsedSeconds = 200;
  input.bytesOut = 0;
  input.destinationIp = "";
  input.destinationReputation = "";
  input.loginCountry = "";
  input.baselineCountry = "";
  input.travelMinutes = 0;
  input.processName = "";
  input.parentProcess = "";
  input.isEncodedCommand = false;
  input.dnsVolumeRatio = 0;
  input.suspiciousDomainRatio = 0;
  input.targetCriticality = "high";
  const created = await EventService.ingestEvent(input);
  const risk = typeof created.get_riskScore === "function" ? created.get_riskScore() : created.riskScore;
  const severity = typeof created.get_severity === "function" ? created.get_severity() : created.severity;
  const incident = created.get_incident();
  const incidentId = incident && typeof incident.get_id === "function" ? incident.get_id() : (incident?.id ?? "n/a");
  const indicators = typeof created.get_indicators === "function" ? created.get_indicators() : (created.indicators ?? []);
  console.log(
    "[6] ingestEvent -> risk:",
    risk,
    "severity:",
    severity,
    "incident:",
    incidentId,
    "indicators:",
    indicators.length ?? "n/a"
  );

  const fetchedIncident = await IncidentService.getIncident(incidentId);
  console.log("[7] incident title:", fetchedIncident.get_title(), "status:", fetchedIncident.get_status());

  const incidents = await IncidentService.getIncidents("all", "all");
  console.log("[8] incident list:", incidents.length, "first:", incidents[0]?.get_id?.());

  const actions = await ResponseService.getRecommendedActions(incidentId);
  console.log("[9] response actions:", actions.length, "first type:", actions[0]?.get_actionType?.());

  if (actions.length > 0) {
    const approved = await ResponseService.approveResponseAction(
      actions[0].get_id(),
      "smoke-tester",
      "smoke approval"
    );
    console.log("[10] approveAction ->", approved.get_status());
    if (actions.length > 1) {
      const rejected = await ResponseService.rejectResponseAction(
        actions[1].get_id(),
        "smoke-tester",
        "smoke rejection"
      );
      console.log("[11] rejectAction ->", rejected.get_status());
    }
  }

  const audits = await AuditService.getAuditLogs(5, "all");
  console.log("[12] audit entries:", audits.length, "first:", audits[0]?.get_action?.());

  const history = await IncidentService.getIncidentHistory(incidentId);
  console.log("[13] incident history:", history.length);

  const newInput = new CreateIncidentInput();
  newInput.title = "DTO input smoke incident";
  newInput.description = "Created via typed DTO parameter";
  newInput.severity = "low";
  newInput.category = "network_anomaly";
  newInput.riskScore = 15;
  newInput.endpointId = "EP-001";
  newInput.sourceEventId = "";
  const dtoIncident = await IncidentService.createIncident(newInput);
  console.log("[14] createIncident(DTO) ->", dtoIncident.get_id(), dtoIncident.get_title());

  const stats2 = await IncidentService.getSecurityStats();
  console.log("[15] securityStats total:", stats2.get_totalIncidents(), "avgRisk:", stats2.get_avgRiskScore());

  console.log("GATEWAY SMOKE TEST PASSED");
  process.exit(0);
}

main().catch((err) => {
  console.error("GATEWAY SMOKE TEST FAILED:", err);
  process.exit(1);
});
