"""Demo dataset for a FICTIONAL organisation ("Meridian Pay Ltd", a small
fintech). All names and figures are invented for demonstration."""
from __future__ import annotations

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from risk_engine.models import Asset, Control, Risk, Threat, Vulnerability

ORGANISATION = "Meridian Pay Ltd (fictional)"

ASSETS = [
    # name, type, department, owner, criticality, description
    ("Core payments database", "Information", "IT Operations", "Head of Platform", 5,
     "PostgreSQL cluster holding cardholder and transaction data"),
    ("Customer onboarding portal", "Software", "Engineering", "Engineering Manager", 5,
     "Public web app for KYC and account opening"),
    ("Payroll system", "Service", "HR", "HR Director", 4, "SaaS payroll and employee records"),
    ("General ledger", "Software", "Finance", "Financial Controller", 5,
     "ERP finance module and month-end close"),
    ("Employee laptops", "Hardware", "IT Operations", "IT Service Manager", 3,
     "~180 managed Windows and macOS endpoints"),
    ("Source code repositories", "Information", "Engineering", "CTO", 4,
     "Git hosting for all product code"),
    ("Customer support CRM", "Service", "Customer Service", "Support Lead", 4,
     "Ticketing with customer PII and call recordings"),
    ("Cloud production account", "Service", "IT Operations", "Head of Platform", 5,
     "IaaS tenancy hosting production workloads"),
    ("Backup storage", "Information", "IT Operations", "IT Service Manager", 4,
     "Immutable off-site backups"),
    ("Contract repository", "Information", "Legal", "General Counsel", 3,
     "Supplier and customer contracts"),
    ("Head office", "Physical", "IT Operations", "Facilities Manager", 3,
     "Leased office floor with comms room"),
    ("Finance team", "People", "Finance", "CFO", 4, "Staff authorised to release payments"),
    ("Card processing API", "Software", "Engineering", "Engineering Manager", 5,
     "Partner-facing API for authorisations"),
    ("HR case files", "Information", "HR", "HR Director", 4,
     "Disciplinary and medical records (special category data)"),
]

THREATS = [
    ("Ransomware attack", "Ransomware / Malware", "Encryption of systems and data for extortion"),
    ("Data exfiltration", "Data Loss / Leakage", "Unauthorised transfer of sensitive data out"),
    ("Credential stuffing", "Unauthorized Access", "Reuse of breached passwords against logins"),
    ("Malicious insider", "Insider Threat", "Employee abusing legitimate access"),
    ("Spear phishing", "Phishing / Social Engineering", "Targeted email leading to compromise"),
    ("SaaS provider breach", "Supplier / Third-Party Failure", "Compromise of a key supplier"),
    ("Exploitation of unpatched CVE", "Vulnerability Exploitation", "Known vuln exploited"),
    ("Cloud region outage", "Service Outage / Disruption", "Loss of a hosting region"),
    ("Office fire or flood", "Physical / Environmental", "Physical damage to premises"),
    ("Business email compromise", "Fraud", "Fraudulent payment instruction via spoofed email"),
    ("GDPR breach of special category data", "Regulatory Non-Compliance",
     "Mishandling of sensitive personal data"),
]

# asset, threat, vulnerability, L, I, owner, treatment, controls
RISKS = [
    ("Core payments database", "Ransomware attack", "Flat network between office and prod", 4, 5,
     "Head of Platform", "Mitigate", ["8.7", "8.13", "8.22", "8.16"]),
    ("Core payments database", "Data exfiltration", "No DLP on database egress", 3, 5,
     "Head of Platform", "Mitigate", ["8.12", "8.24", "8.15"]),
    ("Customer onboarding portal", "Credential stuffing", "No MFA for customer logins", 5, 4,
     "Engineering Manager", "Mitigate", ["8.5", "5.17", "8.16"]),
    ("Customer onboarding portal", "Exploitation of unpatched CVE",
     "Monthly patch cycle for internet-facing app", 4, 5, "Engineering Manager", "Mitigate",
     ["8.8", "8.29", "8.25", "8.28"]),
    ("Payroll system", "SaaS provider breach", "Supplier SOC 2 report not reviewed", 2, 4,
     "HR Director", "Transfer", ["5.19", "5.20", "5.22"]),
    ("General ledger", "Malicious insider", "Same user can create and approve journals", 3, 4,
     "Financial Controller", "Mitigate", ["5.3", "8.2", "8.15"]),
    ("Employee laptops", "Spear phishing", "Local admin rights on laptops", 4, 3,
     "IT Service Manager", "Mitigate", ["6.3", "8.7", "8.1", "8.23"]),
    ("Source code repositories", "Malicious insider", "Broad write access to main branches", 2, 4,
     "CTO", "Mitigate", ["8.4", "8.2", "8.32"]),
    ("Source code repositories", "Data exfiltration", "Secrets occasionally committed to repos", 3,
     4, "CTO", "Mitigate", ["8.28", "8.12", "8.4"]),
    ("Customer support CRM", "Data exfiltration", "Bulk export available to all agents", 3, 4,
     "Support Lead", "Mitigate", ["8.3", "8.11", "8.12"]),
    ("Cloud production account", "Cloud region outage", "Single-region deployment", 2, 5,
     "Head of Platform", "Mitigate", ["8.14", "5.30", "8.13"]),
    ("Cloud production account", "Credential stuffing", "Long-lived access keys in CI", 3, 5,
     "Head of Platform", "Mitigate", ["5.17", "8.2", "8.5", "5.23"]),
    ("Backup storage", "Ransomware attack", "Backups reachable from domain admin accounts", 3, 5,
     "IT Service Manager", "Mitigate", ["8.13", "8.2", "5.30"]),
    ("Contract repository", "Data exfiltration", "Shared links without expiry", 2, 3,
     "General Counsel", "Accept", ["5.12", "5.14"]),
    ("Head office", "Office fire or flood", "Comms room below ground level", 2, 3,
     "Facilities Manager", "Mitigate", ["7.5", "7.11", "8.14"]),
    ("Finance team", "Business email compromise", "Payment changes approved by email", 4, 5,
     "CFO", "Mitigate", ["5.3", "6.3", "8.23", "5.14"]),
    ("Card processing API", "Exploitation of unpatched CVE", "Third-party library drift", 3, 5,
     "Engineering Manager", "Mitigate", ["8.8", "8.9", "8.29", "5.7"]),
    ("Card processing API", "Credential stuffing", "API keys without rotation", 3, 4,
     "Engineering Manager", "Mitigate", ["8.5", "5.17", "8.15"]),
    ("HR case files", "GDPR breach of special category data",
     "Case files stored on shared drive", 3, 5, "HR Director", "Mitigate",
     ["5.34", "8.3", "5.12", "8.10"]),
    ("HR case files", "Malicious insider", "No access review for HR share", 2, 4, "HR Director",
     "Mitigate", ["5.18", "8.15", "6.4"]),
]

STATUS = {  # anything not listed defaults to Implemented (mature baseline)
    "Partially implemented": ["8.12", "8.11", "5.3", "8.22", "5.22", "8.16", "5.30", "8.4", "5.18",
                              "8.9", "6.7", "5.23"],
    "Planned": ["8.14", "8.10", "5.7", "8.33", "8.34"],
}

EXCLUSIONS = {
    "8.30": "No software development is outsourced; all development is performed by employees.",
    "7.12": "No owned premises cabling: office network and cabling are provided and maintained "
            "by the landlord under the lease (supplier risk handled under A.5.19-5.22).",
}

INCLUSION_BASELINE = "Baseline: ISMS governance / regulatory requirement (PCI DSS, UK GDPR)"
NO_BASELINE = {"7.9", "7.13"}  # left unjustified on purpose: shows the SoA consistency check


def seed(session: Session) -> bool:
    """Load the demo dataset if the register is empty. Returns True if seeded."""
    if session.scalar(select(func.count(Asset.id))):
        return False

    assets = {a[0]: Asset(name=a[0], type=a[1], department=a[2], owner=a[3], criticality=a[4],
                          description=a[5]) for a in ASSETS}
    threats = {t[0]: Threat(name=t[0], category=t[1], description=t[2]) for t in THREATS}
    session.add_all([*assets.values(), *threats.values()])

    controls = {c.id: c for c in session.scalars(select(Control))}
    for status, ids in STATUS.items():
        for cid in ids:
            controls[cid].status = status
    for c in controls.values():
        if c.id not in STATUS["Partially implemented"] + STATUS["Planned"]:
            c.status = "Implemented"
        if c.id in EXCLUSIONS:
            c.applicable, c.exclusion_justification = False, EXCLUSIONS[c.id]
        elif c.id not in NO_BASELINE:
            c.inclusion_reason = INCLUSION_BASELINE

    for asset, threat, vuln, lik, imp, owner, treatment, ctrl_ids in RISKS:
        v = Vulnerability(asset=assets[asset], description=vuln)
        session.add(Risk(asset=assets[asset], threat=threats[threat], vulnerability=v,
                         likelihood=lik, impact=imp, owner=owner, treatment=treatment,
                         controls=[controls[c] for c in ctrl_ids]))
    session.commit()
    return True
