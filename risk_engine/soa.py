"""Statement of Applicability (ISO/IEC 27001:2022 clause 6.1.3 d) generator.

The SoA must list every Annex A control, say whether it is applicable,
justify inclusion and exclusion, and state implementation status. This
module builds it from the register and runs the consistency checks an
auditor would run by hand.
"""
from __future__ import annotations

import io
from dataclasses import dataclass
from datetime import date

import pandas as pd
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from risk_engine.annex_a import sort_key
from risk_engine.models import Control

SOA_COLUMNS = [
    "Control", "Title", "Theme", "Applicable", "Justification for inclusion",
    "Implementation status", "Treats risks", "Justification for exclusion",
]


@dataclass(frozen=True)
class SoaIssue:
    """A consistency problem that would be raised in an audit."""

    control: str
    severity: str  # "Nonconformity" | "Observation"
    message: str


def _controls(session: Session) -> list[Control]:
    stmt = select(Control).options(selectinload(Control.risks))
    return sorted(session.scalars(stmt), key=lambda c: sort_key(c.id))


def build_soa(session: Session) -> pd.DataFrame:
    """Return the SoA: one row per Annex A control (always 93 rows)."""
    rows = []
    for c in _controls(session):
        risk_refs = ", ".join(r.ref for r in sorted(c.risks, key=lambda r: r.id))
        reasons = []
        if c.applicable and risk_refs:
            reasons.append(f"Risk treatment ({risk_refs})")
        if c.applicable and c.inclusion_reason:
            reasons.append(c.inclusion_reason)
        rows.append({
            "Control": f"A.{c.id}",
            "Title": c.title,
            "Theme": c.theme,
            "Applicable": "Yes" if c.applicable else "No",
            "Justification for inclusion": "; ".join(reasons),
            "Implementation status": c.status if c.applicable else "N/A",
            "Treats risks": risk_refs,
            "Justification for exclusion": "" if c.applicable else c.exclusion_justification,
        })
    return pd.DataFrame(rows, columns=SOA_COLUMNS)


def validate_soa(session: Session) -> list[SoaIssue]:
    """Run auditor-style consistency checks on the SoA."""
    issues: list[SoaIssue] = []
    for c in _controls(session):
        if not c.applicable and not c.exclusion_justification.strip():
            issues.append(SoaIssue(c.id, "Nonconformity", "Excluded without a justification"))
        if not c.applicable and c.risks:
            refs = ", ".join(r.ref for r in c.risks)
            issues.append(SoaIssue(
                c.id, "Nonconformity", f"Excluded but selected to treat {refs}"))
        if c.applicable and not c.risks and not c.inclusion_reason.strip():
            issues.append(SoaIssue(
                c.id, "Observation", "Applicable but no risk or requirement justifies it"))
    return issues


def soa_summary(soa: pd.DataFrame) -> dict[str, int]:
    """Headline numbers for the dashboard."""
    applicable = soa[soa["Applicable"] == "Yes"]
    return {
        "total": len(soa),
        "applicable": len(applicable),
        "excluded": int((soa["Applicable"] == "No").sum()),
        "implemented": int((applicable["Implementation status"] == "Implemented").sum()),
        "partial": int((applicable["Implementation status"] == "Partially implemented").sum()),
        "planned": int((applicable["Implementation status"] == "Planned").sum()),
    }


def soa_to_excel(soa: pd.DataFrame, organisation: str = "Demo Organisation") -> bytes:
    """Render the SoA as a formatted .xlsx workbook and return its bytes."""
    buf = io.BytesIO()
    with pd.ExcelWriter(buf, engine="openpyxl") as xl:
        soa.to_excel(xl, sheet_name="Statement of Applicability", index=False, startrow=3)
        ws = xl.sheets["Statement of Applicability"]
        ws["A1"] = f"{organisation}: Statement of Applicability (ISO/IEC 27001:2022)"
        ws["A2"] = f"Generated {date.today().isoformat()} by ISO-27001-Risk-Engine"
        widths = [9, 48, 15, 11, 48, 22, 22, 48]
        for col, width in zip("ABCDEFGH", widths, strict=True):
            ws.column_dimensions[col].width = width
        ws.freeze_panes = "C5"
        ws.auto_filter.ref = f"A4:H{len(soa) + 4}"
    return buf.getvalue()
