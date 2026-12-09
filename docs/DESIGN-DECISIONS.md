# Design decisions

### DD-01: A relational model instead of a spreadsheet
**Decision:** Assets, threats, vulnerabilities, risks and controls are separate tables, with a many-to-many risk↔control link (SQLAlchemy 2.0, SQLite by default, Postgres via URL).
**Why:** The SoA's "justification for inclusion" *is* that link. Storing it once means the SoA can't drift from the register. Deleting an asset cascades to its risks, so no orphans are left behind.
**Trade-off:** It's less free-form than a spreadsheet. Users can't invent columns.

### DD-02: An explicit, capped residual-risk model
**Decision:** Preventive controls reduce likelihood and detective/corrective controls reduce impact. Credit is weighted by implementation status and capped at 2 levels per dimension, with a floor of 1.
**Why:** ISO 27005 doesn't prescribe a formula, and many registers simply let the owner type a residual score. A rule makes the result reproducible by an auditor. The cap stops ten weak controls from turning a Critical into a Low.
**Trade-off:** It ignores control *strength* and overlap. A real deployment would add an effectiveness rating per risk–control pair, sourced from control testing.

### DD-03: Control effect from the ISO 27002 "control type" attribute
**Decision:** Each Annex A control carries one dominant effect (preventive, detective or corrective).
**Why:** It's defensible because ISO 27002:2022 provides the attribute, and it's simple enough to explain in one sentence.
**Trade-off:** Several controls are officially more than one type (for example, 8.7 malware protection). I chose the dominant one and recorded it in `annex_a.py` so it can be reviewed.

### DD-04: Suggestions are rule-based, not ML
**Decision:** A static threat-category → controls map, ordered by how directly each control treats the threat.
**Why:** It's transparent, testable and reviewable by a GRC lead, and every suggestion can be traced. The owner still decides, and the suggestions are only defaults.

### DD-05: The SoA checks itself
**Decision:** `validate_soa()` raises a **Nonconformity** for an exclusion with no justification, or for an excluded control that still treats a risk, and an **Observation** for an applicable control with no reason.
**Why:** These are the inconsistencies auditors actually find. Two observations are left in the demo data on purpose to show the check working.

### DD-06: Streamlit for the UI, with the logic in a plain package
**Decision:** All logic lives in `risk_engine/` with no Streamlit imports. The UI is a thin layer, tested headlessly with `streamlit.testing.v1.AppTest`.
**Why:** It's quick to build, and the engine can be reused from a CLI, an API or a scheduled job (for example, a monthly SoA export) without the UI.
**Trade-off:** Streamlit isn't multi-user and has no authentication. A production version would sit behind SSO, with an audit trail on every change. Clause 7.5 requires control of documented information.

### DD-07: Risk-accept a blocked dependency fix rather than disable the audit
**Decision:** Pillow CVEs that can only be fixed in Pillow 13, which Streamlit blocks, are listed in `security/accepted-vulns.txt` with exposure, owner and review date. CI ignores only those IDs.
**Why:** A blanket `|| true` hides future findings. A scoped, documented exception is what a risk acceptance should be.
