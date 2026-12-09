"""Rule-based control suggestion: threat category -> candidate Annex A controls.

The mapping is a starting point for the risk owner, not a decision: it puts
the controls that usually treat a threat at the top of the list so nobody
has to scroll through 93 controls from memory.
"""
from __future__ import annotations

from risk_engine.annex_a import ANNEX_A_BY_ID

THREAT_CATEGORIES = [
    "Ransomware / Malware",
    "Data Loss / Leakage",
    "Unauthorized Access",
    "Insider Threat",
    "Phishing / Social Engineering",
    "Supplier / Third-Party Failure",
    "Vulnerability Exploitation",
    "Service Outage / Disruption",
    "Physical / Environmental",
    "Fraud",
    "Regulatory Non-Compliance",
]

# Ordered by how directly each control treats the threat.
SUGGESTIONS: dict[str, list[str]] = {
    "Ransomware / Malware": ["8.7", "8.13", "8.8", "8.22", "8.1", "8.16", "5.26", "6.3"],
    "Data Loss / Leakage": ["8.12", "8.11", "5.12", "8.24", "5.14", "8.10", "5.34", "8.3"],
    "Unauthorized Access": ["5.15", "8.5", "8.2", "5.18", "5.16", "5.17", "8.3", "8.15"],
    "Insider Threat": ["5.3", "6.1", "8.2", "8.15", "8.16", "6.4", "6.5", "5.18"],
    "Phishing / Social Engineering": ["6.3", "8.23", "8.5", "6.8", "8.7", "5.25"],
    "Supplier / Third-Party Failure": ["5.19", "5.20", "5.21", "5.22", "5.23", "5.30"],
    "Vulnerability Exploitation": ["8.8", "8.9", "8.29", "8.28", "8.25", "8.20", "5.7"],
    "Service Outage / Disruption": ["8.14", "8.13", "5.30", "5.29", "8.6", "7.11", "8.32"],
    "Physical / Environmental": ["7.1", "7.2", "7.4", "7.5", "7.8", "7.11", "7.14"],
    "Fraud": ["5.3", "8.15", "8.16", "5.18", "8.5", "5.36"],
    "Regulatory Non-Compliance": ["5.31", "5.34", "5.33", "5.35", "5.36", "5.1"],
}


def suggest_controls(category: str, limit: int | None = None) -> list[str]:
    """Return suggested Annex A control IDs for a threat category ([] if unknown)."""
    ids = [cid for cid in SUGGESTIONS.get(category, []) if cid in ANNEX_A_BY_ID]
    return ids[:limit] if limit else ids
