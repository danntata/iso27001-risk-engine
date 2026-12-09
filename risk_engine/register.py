"""Pandas views over the ORM: the risk register and the heatmap matrices."""
from __future__ import annotations

import pandas as pd
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from risk_engine.annex_a import sort_key
from risk_engine.models import Asset, Risk

REGISTER_COLUMNS = [
    "Ref", "Asset", "Department", "Threat", "Category", "Vulnerability", "Owner",
    "L", "I", "Inherent", "Inherent level", "Controls", "Res. L", "Res. I",
    "Residual", "Residual level", "Reduction %", "Within appetite", "Treatment",
]


def load_risks(session: Session) -> list[Risk]:
    """Load all risks with relationships eagerly (avoids N+1 queries)."""
    stmt = select(Risk).options(
        selectinload(Risk.asset), selectinload(Risk.threat),
        selectinload(Risk.vulnerability), selectinload(Risk.controls),
    ).order_by(Risk.id)
    return list(session.scalars(stmt))


def risk_register(session: Session) -> pd.DataFrame:
    """Return the full risk register as a DataFrame (one row per risk)."""
    rows = []
    for r in load_risks(session):
        s = r.scoring
        rows.append({
            "Ref": r.ref,
            "Asset": r.asset.name,
            "Department": r.asset.department,
            "Threat": r.threat.name,
            "Category": r.threat.category,
            "Vulnerability": r.vulnerability.description if r.vulnerability else "",
            "Owner": r.owner,
            "L": s.likelihood,
            "I": s.impact,
            "Inherent": s.inherent,
            "Inherent level": s.inherent_level,
            "Controls": ", ".join(sorted((c.id for c in r.controls), key=sort_key)),
            "Res. L": s.residual_likelihood,
            "Res. I": s.residual_impact,
            "Residual": s.residual,
            "Residual level": s.residual_level,
            "Reduction %": s.reduction_pct,
            "Within appetite": s.within_appetite,
            "Treatment": r.treatment,
        })
    return pd.DataFrame(rows, columns=REGISTER_COLUMNS)


def matrix_counts(register: pd.DataFrame, residual: bool = False) -> pd.DataFrame:
    """5x5 count matrix: rows = impact 5..1 (top-down), cols = likelihood 1..5."""
    l_col, i_col = ("Res. L", "Res. I") if residual else ("L", "I")
    grid = pd.DataFrame(0, index=range(5, 0, -1), columns=range(1, 6))
    for (lik, imp), n in register.groupby([l_col, i_col]).size().items():
        grid.loc[imp, lik] = n
    return grid


def department_heatmap(register: pd.DataFrame, residual: bool = True) -> pd.DataFrame:
    """Departments x risk level: count of risks (residual by default)."""
    col = "Residual level" if residual else "Inherent level"
    levels = ["Low", "Medium", "High", "Critical"]
    return (
        register.pivot_table(index="Department", columns=col, values="Ref", aggfunc="count")
        .reindex(columns=levels).fillna(0).astype(int)
    )


def asset_table(session: Session) -> pd.DataFrame:
    """Assets as a DataFrame for the asset manager."""
    assets = session.scalars(select(Asset).order_by(Asset.id))
    return pd.DataFrame(
        [{"ID": a.id, "Name": a.name, "Type": a.type, "Department": a.department,
          "Owner": a.owner, "Criticality": a.criticality, "Description": a.description}
         for a in assets],
        columns=["ID", "Name", "Type", "Department", "Owner", "Criticality", "Description"],
    )
