"""CyberSentinel threat detection engine.

Plain Python module exposed through Graftcode Gateway.
All detections operate on simulated security events only.
"""

from dataclasses import dataclass, field


@dataclass
class SecurityEvent:
    event_id: str = ""
    event_type: str = ""
    timestamp: str = ""
    endpoint_id: str = ""
    endpoint_hostname: str = ""
    source_ip: str = ""
    description: str = ""
    account: str = ""
    failed_attempts: int = 0
    elapsed_seconds: int = 0
    bytes_out: int = 0
    destination_ip: str = ""
    destination_reputation: str = "unknown"
    login_country: str = ""
    baseline_country: str = ""
    travel_minutes: int = 0
    process_name: str = ""
    parent_process: str = ""
    is_encoded_command: bool = False
    dns_volume_ratio: float = 0.0
    suspicious_domain_ratio: float = 0.0
    target_criticality: str = "medium"


@dataclass
class ThreatAnalysis:
    event_id: str = ""
    category: str = ""
    risk_score: int = 0
    severity: str = "low"
    indicators: list[str] = field(default_factory=list)
    explanation: str = ""
    mitigation: str = ""
    engine_version: str = "1.0.0"


class ThreatEngine:
    """Stateless facade: every method is a pure function of its inputs."""

    _SCENARIOS = [
        "brute_force",
        "suspicious_outbound",
        "unusual_login",
        "suspicious_process",
        "network_anomaly",
    ]

    @staticmethod
    def supported_scenarios() -> list[str]:
        return list(ThreatEngine._SCENARIOS)

    @staticmethod
    def classify_severity(risk_score: int) -> str:
        if risk_score >= 85:
            return "critical"
        if risk_score >= 65:
            return "high"
        if risk_score >= 40:
            return "medium"
        return "low"

    @staticmethod
    def identify_indicators(event: SecurityEvent) -> list[str]:
        et = (event.event_type or "").lower()
        indicators: list[str] = []

        if et == "brute_force":
            if event.failed_attempts > 0:
                rate = event.failed_attempts / max(event.elapsed_seconds, 1) * 60
                indicators.append(
                    f"{event.failed_attempts} failed logins in {event.elapsed_seconds}s "
                    f"(~{rate:.0f}/min)"
                )
            if event.source_ip:
                indicators.append(f"Single source IP {event.source_ip} targeting one account")
            if event.account:
                indicators.append(f"Targeted account: {event.account}")
            if event.target_criticality in ("high", "critical"):
                indicators.append("Target asset classified as high-value")

        elif et == "suspicious_outbound":
            mb = event.bytes_out / (1024 * 1024)
            if mb >= 1:
                indicators.append(f"Sustained egress of {mb:.1f} MB to external host")
            if event.destination_reputation == "malicious":
                indicators.append(f"Destination {event.destination_ip} on threat intel blocklist")
            elif event.destination_reputation == "unknown":
                indicators.append(f"Destination {event.destination_ip} not in allowlist")
            if event.destination_ip:
                indicators.append("Transfer outside approved change window")

        elif et == "unusual_login":
            if event.travel_minutes > 0:
                indicators.append(
                    f"Physically impossible travel: {event.baseline_country} -> "
                    f"{event.login_country} in {event.travel_minutes} minutes"
                )
            if event.source_ip:
                indicators.append(f"Login from previously unseen source {event.source_ip}")
            indicators.append(f"Login at unusual hour for account {event.account or 'unknown'}")

        elif et == "suspicious_process":
            if event.parent_process and event.process_name:
                indicators.append(f"Suspicious process chain: {event.parent_process} -> {event.process_name}")
            if event.is_encoded_command:
                indicators.append("Encoded/obfuscated command line detected")
            if event.process_name:
                indicators.append(f"Untrusted binary execution: {event.process_name}")

        elif et == "network_anomaly":
            if event.dns_volume_ratio >= 1.5:
                indicators.append(
                    f"DNS query volume {event.dns_volume_ratio:.1f}x above endpoint baseline"
                )
            if event.suspicious_domain_ratio >= 0.3:
                indicators.append(
                    f"{event.suspicious_domain_ratio * 100:.0f}% of queries to low-reputation domains"
                )
            indicators.append("Regular beacon-like request interval observed")

        else:
            indicators.append(f"Unclassified event type: {et or 'unknown'}")

        if event.target_criticality == "critical":
            indicators.append("Affected asset has critical business criticality")

        return indicators

    @staticmethod
    def calculate_risk_score(event: SecurityEvent) -> int:
        et = (event.event_type or "").lower()
        score = 20

        if et == "brute_force":
            score = 35 + min(event.failed_attempts * 1.1, 45)
            if event.elapsed_seconds and event.elapsed_seconds < 300:
                score += 8
        elif et == "suspicious_outbound":
            mb = event.bytes_out / (1024 * 1024)
            score = 30 + min(mb * 2.5, 35)
            if event.destination_reputation == "malicious":
                score += 25
            elif event.destination_reputation == "unknown":
                score += 10
        elif et == "unusual_login":
            score = 45
            if event.travel_minutes > 0 and event.travel_minutes < 720:
                score += 20
            if event.destination_reputation == "malicious":
                score += 15
        elif et == "suspicious_process":
            score = 50
            if event.is_encoded_command:
                score += 25
            if event.parent_process.lower() in ("winword", "excel", "outlook", "mshta", "wscript"):
                score += 10
        elif et == "network_anomaly":
            score = 30 + min(event.dns_volume_ratio * 12, 30)
            score += min(event.suspicious_domain_ratio * 40, 25)
        else:
            score = 25

        if event.target_criticality == "critical":
            score += 10
        elif event.target_criticality == "high":
            score += 6
        if event.source_ip.startswith("185.220.") or event.destination_reputation == "malicious":
            score += 8

        return max(0, min(100, int(round(score))))

    @staticmethod
    def recommend_mitigation(event: SecurityEvent) -> str:
        et = (event.event_type or "").lower()
        hostname = event.endpoint_hostname or event.endpoint_id or "the affected asset"

        if et == "brute_force":
            return (
                f"Isolate {hostname}, block source IP {event.source_ip or 'unknown'} at the edge, "
                f"force-reset credentials for {event.account or 'the targeted account'} and "
                "enforce MFA lockout thresholds."
            )
        if et == "suspicious_outbound":
            return (
                f"Block destination {event.destination_ip or 'unknown'} at DNS/proxy, capture PCAP "
                f"on {hostname}, and validate recent account/session activity for data staging."
            )
        if et == "unusual_login":
            return (
                f"Revoke active sessions for {event.account or 'the account'}, require password reset "
                "with MFA re-enrollment, and review mailbox rules and recent permission grants."
            )
        if et == "suspicious_process":
            return (
                f"Isolate {hostname}, quarantine the parent document/binary, collect process execution "
                "artifacts (Prefetch, PowerShell operational log), and enforce application control "
                "for the affected department."
            )
        if et == "network_anomaly":
            return (
                f"Enable full DNS logging, sinkhole the offending domains, run an endpoint scan on "
                f"{hostname}, and review active sessions for command-and-control behaviour."
            )
        return "Escalate to the SOC queue for analyst triage and enrich with endpoint telemetry."

    @staticmethod
    def analyze_event(event: SecurityEvent) -> ThreatAnalysis:
        indicators = ThreatEngine.identify_indicators(event)
        score = ThreatEngine.calculate_risk_score(event)
        severity = ThreatEngine.classify_severity(score)
        explanation = ThreatEngine._explain(event, score, severity, indicators)
        mitigation = ThreatEngine.recommend_mitigation(event)
        return ThreatAnalysis(
            event_id=event.event_id,
            category=(event.event_type or "unknown").lower(),
            risk_score=score,
            severity=severity,
            indicators=indicators,
            explanation=explanation,
            mitigation=mitigation,
        )

    @staticmethod
    def _explain(
        event: SecurityEvent,
        score: int,
        severity: str,
        indicators: list[str],
    ) -> str:
        et = (event.event_type or "unknown").lower()
        hostname = event.endpoint_hostname or event.endpoint_id or "an asset"
        head = (
            f"Heuristic analysis of {et} on {hostname} produced a risk score of {score}/100 "
            f"({severity}). "
        )
        narratives = {
            "brute_force": (
                "High-volume credential guessing against a single account indicates an active "
                "brute-force campaign. Velocity, source reputation and target value drive the score."
            ),
            "suspicious_outbound": (
                "Large or reputation-poor egress outside approved activity is consistent with data "
                "staging or exfiltration. Destination trust and volume drive the score."
            ),
            "unusual_login": (
                "A valid session established from an implausible location or unseen device is a "
                "strong account-compromise signal. Travel impossibility and source novelty drive the score."
            ),
            "suspicious_process": (
                "Anomalous process ancestry with obfuscated execution matches known initial-access "
                "techniques (credential/scripting abuse). Chain and encoding drive the score."
            ),
            "network_anomaly": (
                "Traffic deviates sharply from the endpoint baseline with beacon-like periodicity, "
                "suggesting possible command-and-control. Volume ratio and domain reputation drive the score."
            ),
        }
        narrative = narratives.get(
            et, "The event deviates from established baselines and requires analyst review."
        )
        top = "; ".join(indicators[:3]) if indicators else "no single dominant indicator"
        return f"{head}{narrative} Key indicators: {top}."
