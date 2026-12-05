import { GraftConfig } from "@graft/npm-cybersentinel-incident-service";
import { ThreatEngine } from "@graft/pypi-cybersentinel-threat-engine_c2x6x4";

// Connect to gateway running on localhost with Docker port mapping
// Port 8080 = Node.js gateway WS, Port 8081 = Python gateway WS
// For browser HTTP/2 with auth headers: use https://localhost:8080/h2 (gg v1.3.0 serves Vision/WS on same port)
GraftConfig.host = "https://localhost:8080/h2";
GraftConfig.stateless = true;

// Set up headers for gateway authentication
// These are set once at startup; per-call tokens use invokeWithHeaders
GraftConfig.setHeaders({
  // Authorization: "Bearer your-jwt-token",
  // X-Tenant-Id: "your-tenant"
});

// Export types for use in components
export type { 
  Incident, 
  SecurityEvent, 
  IncidentService, 
  EventService, 
  DashboardService, 
  ResponseService, 
  AuditService,
  CreateIncidentInput,
  IngestEventInput,
  IngestEventResult,
  DashboardStats,
  SeverityCount,
  TimelinePoint,
  EndpointOverview,
  SecurityStats,
  Endpoint,
  AuditLog,
  ResponseAction,
  Investigation
} from "@graft/npm-cybersentinel-incident-service";

export { ThreatEngine };

// Helper to connect to gateway mode when needed
// For HTTP/2 with auth headers (browser): point to https://host:port/h2
// For WebSocket stateful with tokens: pass tokens as method arguments (exception to never-a-parameter rule)
export function connectToGateway(http2Host: string, wsHost?: string): void {
  // HTTP/2 mode - browser can set headers over this transport
  GraftConfig.host = http2Host;
  GraftConfig.stateless = true;
  
  // If WebSocket mode is needed (stateful), set host and warn about pinning
  if (wsHost) {
    // Note: stateful over WS from browser cannot carry headers - tokens must be passed as arguments
    // GraftConfig.host = `wss://${wsHost}/ws`;
    // GraftConfig.stateless = false;
  }
}