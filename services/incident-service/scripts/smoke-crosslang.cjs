/* Reusable cross-language smoke test: Node consumer -> Graftcode -> Python threat engine.
   Requires the Python gateway running on ws://localhost:8081/ws (see scripts/dev.ps1). */
const {
  GraftConfig,
  ThreatEngine,
  SecurityEvent,
} = require("@graft/pypi-cybersentinel-threat-engine_c2x6x4");

GraftConfig.host = process.env.THREAT_ENGINE_HOST || "ws://localhost:8081/ws";
GraftConfig.stateless = true;

async function main() {
  const scenarios = await ThreatEngine.supportedScenarios();
  console.log("[1] supportedScenarios:", JSON.stringify(scenarios));

  const evt = new SecurityEvent(
    "EVT-SMOKE",
    "brute_force",
    new Date().toISOString(),
    "EP-001",
    "WS-014",
    "185.220.101.44",
    "47 failed SSH/RDP login attempts within 4 minutes",
    "j.martin",
    47,
    240,
    0,
    "",
    "",
    "",
    "",
    0,
    "",
    "",
    false,
    0,
    0,
    "high"
  );

  const analysis = await ThreatEngine.analyzeEvent(evt);
  const risk = typeof analysis.get_riskScore === "function" ? analysis.get_riskScore() : analysis.riskScore;
  const severity = typeof analysis.get_severity === "function" ? analysis.get_severity() : analysis.severity;
  const explanation =
    typeof analysis.get_explanation === "function" ? analysis.get_explanation() : analysis.explanation;
  const mitigation =
    typeof analysis.get_mitigation === "function" ? analysis.get_mitigation() : analysis.mitigation;
  // Note: array-typed DTO fields (analysis.indicators) have no accessor in the generated
  // graft — call identifyIndicators() directly (array return values work fine).
  const indicators = await ThreatEngine.identifyIndicators(evt);

  console.log("[2] analyzeEvent -> risk:", risk, "severity:", severity);
  console.log("[3] indicators:", JSON.stringify(indicators));
  console.log("[4] explanation:", String(explanation).slice(0, 160), "...");
  console.log("[5] mitigation:", String(mitigation).slice(0, 160), "...");

  const score = await ThreatEngine.calculateRiskScore(evt);
  const recommended = await ThreatEngine.recommendMitigation(evt);
  console.log("[6] calculateRiskScore:", score);
  console.log("[7] recommendMitigation ok:", String(recommended).length > 0);

  if (typeof risk !== "number" || risk < 0 || risk > 100) {
    throw new Error(`Invalid risk score: ${risk}`);
  }
  if (!["critical", "high", "medium", "low"].includes(severity)) {
    throw new Error(`Invalid severity: ${severity}`);
  }
  console.log("CROSS-LANGUAGE SMOKE TEST PASSED");
  process.exit(0);
}

main().catch((err) => {
  console.error("SMOKE TEST FAILED:", err);
  process.exit(1);
});
