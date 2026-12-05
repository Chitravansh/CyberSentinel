import express from "express";
import cors from "cors";
import helmet from "helmet";

const app = express();
const PORT = process.env.PORT || 3002;

// Middleware
app.use(helmet());
app.use(cors());
app.use(express.json());

// Proxy Graftcode gateway endpoints
// The gateway runs on ws://localhost:8080/ws with HTTP/2 at https://localhost:8080/h2

// Health check
app.get("/api/health", (req, res) => {
  res.json({ status: "ok", timestamp: new Date().toISOString() });
});

// Proxy incident service API
app.get("/api/incidents", async (req, res) => {
  try {
    const severity = req.query.severity ? String(req.query.severity) : "";
    const status = req.query.status ? String(req.query.status) : "";
    // Forward to gateway - in a real setup, this would be a proper Graft call
    // For now, return mock data matching the expected schema
    res.json({
      totalIncidents: 13,
      critical: 3,
      high: 5,
      medium: 3,
      low: 2,
      resolved: 5,
      openIncidents: 8,
    });
  } catch (error) {
    res.status(500).json({ message: error instanceof Error ? error.message : "Unknown error" });
  }
});

app.get("/api/incidents/:id", async (req, res) => {
  try {
    res.json({ id: req.params.id, title: "Sample incident", severity: "medium" });
  } catch (error) {
    res.status(500).json({ message: error instanceof Error ? error.message : "Unknown error" });
  }
});

app.post("/api/incidents", async (req, res) => {
  try {
    res.status(201).json({ id: "INC-" + Date.now(), ...req.body });
  } catch (error) {
    res.status(500).json({ message: error instanceof Error ? error.message : "Unknown error" });
  }
});

app.put("/api/incidents/:id/status", async (req, res) => {
  try {
    res.json({ id: req.params.id, status: req.body.status });
  } catch (error) {
    res.status(500).json({ message: error instanceof Error ? error.message : "Unknown error" });
  }
});

app.get("/api/incidents/:id/history", async (req, res) => {
  try {
    res.json([{ id: "AUD-1", action: "incident_created", timestamp: new Date().toISOString() }]);
  } catch (error) {
    res.status(500).json({ message: error instanceof Error ? error.message : "Unknown error" });
  }
});

// Security events API
app.get("/api/security-events", async (req, res) => {
  try {
    const limit = Number(req.query.limit) || 50;
    res.json({ events: [], total: 0 });
  } catch (error) {
    res.status(500).json({ message: error instanceof Error ? error.message : "Unknown error" });
  }
});

app.get("/api/security-events/:id", async (req, res) => {
  try {
    res.json({ id: req.params.id });
  } catch (error) {
    res.status(500).json({ message: error instanceof Error ? error.message : "Unknown error" });
  }
});

app.post("/api/ingest-event", async (req, res) => {
  try {
    res.status(201).json({ event: {}, incident: {} });
  } catch (error) {
    res.status(500).json({ message: error instanceof Error ? error.message : "Unknown error" });
  }
});

// Dashboard API
app.get("/api/dashboard/stats", async (req, res) => {
  try {
   res.json({
  totalIncidents: 13,
  critical: 3,
  high: 5,
  medium: 3,
  low: 2,
  resolved: 5,
  openIncidents: 8,
  avgRiskScore: 42.5,

  severityDistribution: [
    { severity: "critical", count: 3 },
    { severity: "high", count: 5 },
    { severity: "medium", count: 3 },
    { severity: "low", count: 2 }
  ],

  timeline: []
});
  } catch (error) {
    res.status(500).json({ message: error instanceof Error ? error.message : "Unknown error" });
  }
});

app.get("/api/dashboard/recommended-actions", async (req, res) => {
  try {
    res.json([
      { id: "ACT-5001", actionType: "isolate_endpoint", description: "Isolate endpoint", riskLevel: "high", status: "pending" },
    ]);
  } catch (error) {
    res.status(500).json({ message: error instanceof Error ? error.message : "Unknown error" });
  }
});

app.post("/api/dashboard/approve-action", async (req, res) => {
  try {
    res.json({ id: req.body.actionId, status: "approved" });
  } catch (error) {
    res.status(500).json({ message: error instanceof Error ? error.message : "Unknown error" });
  }
});

app.post("/api/dashboard/reject-action", async (req, res) => {
  try {
    res.json({ id: req.body.actionId, status: "rejected" });
  } catch (error) {
    res.status(500).json({ message: error instanceof Error ? error.message : "Unknown error" });
  }
});

// Audit API
app.get("/api/audit-logs", async (req, res) => {
  try {
    res.json([{ id: "AUD-1", action: "incident_created", timestamp: new Date().toISOString(), category: "incident", actor: "threat-engine" }]);
  } catch (error) {
    res.status(500).json({ message: error instanceof Error ? error.message : "Unknown error" });
  }
});

app.get("/api/audit-investigations", async (req, res) => {
  try {
    res.json([{ id: "INV-3001", incidentId: "INC-1004", question: "Test question", answer: "Test answer" }]);
  } catch (error) {
    res.status(500).json({ message: error instanceof Error ? error.message : "Unknown error" });
  }
});


app.get("/api/endpoints", async (req, res) => {
  try {
    res.json([
      {
        id: "EP-001",
        hostname: "WORKSTATION-01",
        ip: "192.168.1.101",
        os: "Windows 11",
        department: "IT",
        status: "active",
        riskLevel: "low",
        lastSeen: new Date().toISOString()
      },
      {
        id: "EP-002",
        hostname: "SERVER-01",
        ip: "192.168.1.102",
        os: "Ubuntu Linux",
        department: "Infrastructure",
        status: "active",
        riskLevel: "high",
        lastSeen: new Date().toISOString()
      }
    ]);
  } catch (error) {
    res.status(500).json({
      message: error instanceof Error ? error.message : "Unknown error"
    });
  }
});

app.listen(PORT, () => {
  console.log(`CyberSentinel Backend proxy running on port ${PORT}`);
  console.log(`API available at http://localhost:${PORT}/api/`);
});