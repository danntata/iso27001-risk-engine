"""ISO/IEC 27001:2022 Annex A reference controls (93 controls, 4 themes).

Only control numbers and titles are listed; the normative control text is
ISO copyright and must be read from the standard itself.

`effect` is a simplification of the ISO/IEC 27002:2022 "control type"
attribute, used by the residual-risk model:
  * "preventive"  - lowers LIKELIHOOD (stops the event happening)
  * "detective"   - lowers IMPACT (shortens time-to-detect)
  * "corrective"  - lowers IMPACT (limits damage / speeds recovery)
"""
from __future__ import annotations

from typing import NamedTuple

THEMES = {
    "5": "Organizational",
    "6": "People",
    "7": "Physical",
    "8": "Technological",
}


class AnnexAControl(NamedTuple):
    """A single Annex A reference control."""

    id: str
    title: str
    effect: str

    @property
    def theme(self) -> str:
        """Theme name derived from the clause number (5-8)."""
        return THEMES[self.id.split(".")[0]]


P, D, C = "preventive", "detective", "corrective"

_RAW: list[tuple[str, str, str]] = [
    # --- 5 Organizational controls (37)
    ("5.1", "Policies for information security", P),
    ("5.2", "Information security roles and responsibilities", P),
    ("5.3", "Segregation of duties", P),
    ("5.4", "Management responsibilities", P),
    ("5.5", "Contact with authorities", C),
    ("5.6", "Contact with special interest groups", P),
    ("5.7", "Threat intelligence", D),
    ("5.8", "Information security in project management", P),
    ("5.9", "Inventory of information and other associated assets", P),
    ("5.10", "Acceptable use of information and other associated assets", P),
    ("5.11", "Return of assets", P),
    ("5.12", "Classification of information", P),
    ("5.13", "Labelling of information", P),
    ("5.14", "Information transfer", P),
    ("5.15", "Access control", P),
    ("5.16", "Identity management", P),
    ("5.17", "Authentication information", P),
    ("5.18", "Access rights", P),
    ("5.19", "Information security in supplier relationships", P),
    ("5.20", "Addressing information security within supplier agreements", P),
    ("5.21", "Managing information security in the ICT supply chain", P),
    ("5.22", "Monitoring, review and change management of supplier services", D),
    ("5.23", "Information security for use of cloud services", P),
    ("5.24", "Information security incident management planning and preparation", C),
    ("5.25", "Assessment and decision on information security events", D),
    ("5.26", "Response to information security incidents", C),
    ("5.27", "Learning from information security incidents", C),
    ("5.28", "Collection of evidence", C),
    ("5.29", "Information security during disruption", C),
    ("5.30", "ICT readiness for business continuity", C),
    ("5.31", "Legal, statutory, regulatory and contractual requirements", P),
    ("5.32", "Intellectual property rights", P),
    ("5.33", "Protection of records", P),
    ("5.34", "Privacy and protection of PII", P),
    ("5.35", "Independent review of information security", D),
    ("5.36", "Compliance with policies, rules and standards for information security", D),
    ("5.37", "Documented operating procedures", P),
    # --- 6 People controls (8)
    ("6.1", "Screening", P),
    ("6.2", "Terms and conditions of employment", P),
    ("6.3", "Information security awareness, education and training", P),
    ("6.4", "Disciplinary process", P),
    ("6.5", "Responsibilities after termination or change of employment", P),
    ("6.6", "Confidentiality or non-disclosure agreements", P),
    ("6.7", "Remote working", P),
    ("6.8", "Information security event reporting", D),
    # --- 7 Physical controls (14)
    ("7.1", "Physical security perimeters", P),
    ("7.2", "Physical entry", P),
    ("7.3", "Securing offices, rooms and facilities", P),
    ("7.4", "Physical security monitoring", D),
    ("7.5", "Protecting against physical and environmental threats", P),
    ("7.6", "Working in secure areas", P),
    ("7.7", "Clear desk and clear screen", P),
    ("7.8", "Equipment siting and protection", P),
    ("7.9", "Security of assets off-premises", P),
    ("7.10", "Storage media", P),
    ("7.11", "Supporting utilities", P),
    ("7.12", "Cabling security", P),
    ("7.13", "Equipment maintenance", P),
    ("7.14", "Secure disposal or re-use of equipment", P),
    # --- 8 Technological controls (34)
    ("8.1", "User endpoint devices", P),
    ("8.2", "Privileged access rights", P),
    ("8.3", "Information access restriction", P),
    ("8.4", "Access to source code", P),
    ("8.5", "Secure authentication", P),
    ("8.6", "Capacity management", P),
    ("8.7", "Protection against malware", P),
    ("8.8", "Management of technical vulnerabilities", P),
    ("8.9", "Configuration management", P),
    ("8.10", "Information deletion", P),
    ("8.11", "Data masking", P),
    ("8.12", "Data leakage prevention", D),
    ("8.13", "Information backup", C),
    ("8.14", "Redundancy of information processing facilities", C),
    ("8.15", "Logging", D),
    ("8.16", "Monitoring activities", D),
    ("8.17", "Clock synchronization", D),
    ("8.18", "Use of privileged utility programs", P),
    ("8.19", "Installation of software on operational systems", P),
    ("8.20", "Networks security", P),
    ("8.21", "Security of network services", P),
    ("8.22", "Segregation of networks", P),
    ("8.23", "Web filtering", P),
    ("8.24", "Use of cryptography", P),
    ("8.25", "Secure development life cycle", P),
    ("8.26", "Application security requirements", P),
    ("8.27", "Secure system architecture and engineering principles", P),
    ("8.28", "Secure coding", P),
    ("8.29", "Security testing in development and acceptance", D),
    ("8.30", "Outsourced development", P),
    ("8.31", "Separation of development, test and production environments", P),
    ("8.32", "Change management", P),
    ("8.33", "Test information", P),
    ("8.34", "Protection of information systems during audit testing", P),
]

ANNEX_A: list[AnnexAControl] = [AnnexAControl(*row) for row in _RAW]
ANNEX_A_BY_ID: dict[str, AnnexAControl] = {c.id: c for c in ANNEX_A}


def sort_key(control_id: str) -> tuple[int, int]:
    """Numeric sort key so '5.10' sorts after '5.9'."""
    major, minor = control_id.split(".")
    return int(major), int(minor)
