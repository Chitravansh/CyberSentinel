export class Endpoint {
  id: string = "";
  hostname: string = "";
  ip: string = "";
  os: string = "";
  department: string = "";
  status: string = "";
  riskLevel: string = "";
  lastSeen: string = "";
}

export class SecurityEvent {
  id: string = "";
  eventType: string = "";
  timestamp: string = "";
  endpointId: string = "";
  sourceIp: string = "";
  description: string = "";
  rawPayload: string = "";
  riskScore: number = 0;
  severity: string = "";
  indicators: string[] = [];
  explanation: string = "";
  mitigation: string = "";
  analyzed: boolean = false;
  incidentId: string = "";
}

export class Incident {
  id: string = "";
  title: string = "";
  description: string = "";
  severity: string = "";
  status: string = "";
  category: string = "";
  riskScore: number = 0;
  endpointId: string = "";
  sourceEventId: string = "";
  assignee: string = "";
  createdAt: string = "";
  updatedAt: string = "";
}

export class CreateIncidentInput {
  title: string = "";
  description: string = "";
  severity: string = "";
  category: string = "";
  riskScore: number = 0;
  endpointId: string = "";
  sourceEventId: string = "";
}

export class AuditLog {
  id: string = "";
  timestamp: string = "";
  category: string = "";
  action: string = "";
  actor: string = "";
  entityType: string = "";
  entityId: string = "";
  details: string = "";
}

export class ResponseAction {
  id: string = "";
  incidentId: string = "";
  actionType: string = "";
  description: string = "";
  status: string = "";
  riskLevel: string = "";
  requestedAt: string = "";
  decidedAt: string = "";
  decidedBy: string = "";
  decisionNote: string = "";
}

export class Investigation {
  id: string = "";
  incidentId: string = "";
  question: string = "";
  answer: string = "";
  toolsUsed: string[] = [];
  model: string = "";
  createdAt: string = "";
}

export class SeverityCount {
  severity: string = "";
  count: number = 0;
}

export class TimelinePoint {
  date: string = "";
  total: number = 0;
  critical: number = 0;
  high: number = 0;
  medium: number = 0;
  low: number = 0;
}

export class EndpointOverview {
  total: number = 0;
  online: number = 0;
  isolated: number = 0;
  atRisk: number = 0;
  offline: number = 0;
}

export class DashboardStats {
  totalIncidents: number = 0;
  critical: number = 0;
  high: number = 0;
  medium: number = 0;
  low: number = 0;
  resolved: number = 0;
  openIncidents: number = 0;
  totalEvents: number = 0;
  analyzedEvents: number = 0;
  avgRiskScore: number = 0;
  pendingActions: number = 0;
  timeline: TimelinePoint[] = [];
  severityDistribution: SeverityCount[] = [];
  recentEvents: SecurityEvent[] = [];
  endpoints: EndpointOverview = new EndpointOverview();
}

export class SecurityStats {
  totalIncidents: number = 0;
  critical: number = 0;
  high: number = 0;
  medium: number = 0;
  low: number = 0;
  resolved: number = 0;
  openIncidents: number = 0;
  avgRiskScore: number = 0;
}

export class IngestEventResult {
  event: SecurityEvent = new SecurityEvent();
  incident: Incident = new Incident();
  riskScore: number = 0;
  severity: string = "";
  indicators: string[] = [];
  explanation: string = "";
  mitigation: string = "";
  engine: string = "";
}

export class IngestEventInput {
  eventType: string = "";
  endpointId: string = "";
  sourceIp: string = "";
  description: string = "";
  account: string = "";
  failedAttempts: number = 0;
  elapsedSeconds: number = 0;
  bytesOut: number = 0;
  destinationIp: string = "";
  destinationReputation: string = "";
  loginCountry: string = "";
  baselineCountry: string = "";
  travelMinutes: number = 0;
  processName: string = "";
  parentProcess: string = "";
  isEncodedCommand: boolean = false;
  dnsVolumeRatio: number = 0;
  suspiciousDomainRatio: number = 0;
  targetCriticality: string = "";
}
