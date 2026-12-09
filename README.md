# ISO-27001-Risk-Engine · GRC & Risk Assessment Automation

[![ci](https://github.com/danntata/iso27001-risk-engine/actions/workflows/ci.yml/badge.svg)](https://github.com/danntata/iso27001-risk-engine/actions/workflows/ci.yml)
![ISO 27001:2022](https://img.shields.io/badge/ISO%2FIEC-27001%3A2022-1f4e79)
![ISO 27005](https://img.shields.io/badge/method-ISO%2FIEC%2027005-1f4e79)
![Python](https://img.shields.io/badge/python-3.11%2B-blue)
![Coverage](https://img.shields.io/badge/coverage-99%25-brightgreen)
[![Live demo](https://static.streamlit.io/badges/streamlit_badge_black_white.svg)](https://iso27001-risk-engine.streamlit.app)

A risk register and **Statement of Applicability (SoA) generator** for an
ISO/IEC 27001:2022 ISMS. It scores risks on an ISO 27005 5×5 matrix,
calculates residual risk from the controls actually in place, suggests Annex A
controls for each threat, and exports an audit-ready SoA covering all 93
Annex A controls. It also checks the SoA for the inconsistencies auditors
look for.

> **Professional context:** I work with ISO 27001 risk and control
> frameworks professionally in a regulated financial-services environment.
> This is an independent lab build. The demo organisation, *Meridian Pay Ltd*,
> is fictional, and no employer data is included.

**▶ Live demo:** https://iso27001-risk-engine.streamlit.app (fictional demo data; the free tier sleeps when idle, so the first load can take about 30 seconds)

![Dashboard](evidence/screenshots/01-dashboard.png)

---

## Problem statement

Most ISMS risk registers live in spreadsheets. Scores are typed in by hand,
residual risk is an opinion, nobody can say *why* a control is in the SoA,
and the SoA drifts out of sync with the risk register between audits. Clause
6.1.3 (d) requires the SoA to justify every inclusion and exclusion, and that
is exactly where spreadsheets fail.

The engine makes the link **asset → threat → vulnerability → risk → control →
SoA** explicit in a relational model, so the SoA is *derived*, not
maintained by hand.

## Features

| Feature | What it does | Where |
|---|---|---|
| **Dashboard** | KPIs, inherent vs residual 5×5 heatmaps, residual risk by department, risks above appetite | `ui/dashboard.py` |
| **Asset Manager** | Create, read, update and delete assets: type, department, owner, criticality (Annex A 5.9 inventory) | `ui/assets.py` |
| **Risk Register** | Filterable register with inherent, controls, residual, appetite and treatment, plus CSV export | `ui/risks.py` |
| **Control auto-suggest** | Choosing a threat pre-selects the Annex A controls that usually treat its category; residual score updates live | `risk_engine/suggest.py` |
| **SoA generator** | All 93 controls with applicability, inclusion reason (linked risk IDs), status and exclusion justification. Export to Excel/CSV | `risk_engine/soa.py` |
| **SoA consistency checks** | Flags exclusions with no justification, *excluded controls that still treat a risk*, and applicable controls with no reason | `validate_soa()` |
| **Methodology page** | States the scoring model in-app so results are reproducible | `ui/method.py` |

| Risk register with live control suggestion | Statement of Applicability |
|---|---|
| ![Risk register](evidence/screenshots/03-risk-register.png) | ![SoA](evidence/screenshots/04-controls-soa.png) |

**Sample outputs** generated from the demo data:
[`statement_of_applicability.xlsx`](evidence/sample-exports/statement_of_applicability.xlsx) ·
[`statement_of_applicability.csv`](evidence/sample-exports/statement_of_applicability.csv) ·
[`risk_register.csv`](evidence/sample-exports/risk_register.csv)

## Architecture

```mermaid
flowchart LR
    subgraph UI[Streamlit UI]
      D[Dashboard] --- A[Asset Manager] --- R[Risk Register] --- S[Controls & SoA]
    end
    subgraph Engine[risk_engine package]
      SC[scoring.py<br/>ISO 27005 5×5 + residual model]
      SG[suggest.py<br/>threat → controls]
      SO[soa.py<br/>SoA + consistency checks]
      RG[register.py<br/>pandas views]
      AX[annex_a.py<br/>93 controls]
    end
    DB[(SQLite / Postgres<br/>via SQLAlchemy 2.0)]
    UI --> Engine --> DB
    SO -->|.xlsx / .csv| OUT[[Auditor]]
```

### Data model

```mermaid
erDiagram
    ASSET ||--o{ VULNERABILITY : has
    ASSET ||--o{ RISK : "is exposed to"
    THREAT ||--o{ RISK : causes
    VULNERABILITY |o--o{ RISK : "exploited by"
    RISK }o--o{ CONTROL : "treated by"
    ASSET { string name; string type; string department; int criticality }
    THREAT { string name; string category }
    RISK { int likelihood; int impact; string owner; string treatment }
    CONTROL { string id "e.g. 8.12"; string status; bool applicable; string exclusion_justification }
```

### Scoring model (ISO/IEC 27005)

- **Risk value = Likelihood (1-5) × Impact (1-5).** Bands: Low 1-4, Medium 5-9, High 10-16, Critical 20-25. Appetite: residual ≤ 9.
- **Residual:** preventive controls reduce likelihood. Detective and corrective controls reduce impact. These follow the ISO/IEC 27002:2022 *control type* attribute.
- Credit by status: Implemented = 1 level, Partial = 0.5, Planned = 0. Credits are summed, rounded down and **capped at 2 levels** per dimension, and never go below 1.
- Excluded (not applicable) controls give no credit, even if they're linked to a risk. The SoA check flags that link as a nonconformity.

## How to run

```bash
pip install -r requirements.txt
streamlit run streamlit_app.py           # http://localhost:8501, auto-seeds demo data

# or
docker compose up --build                # bound to 127.0.0.1:8501

# tests: 36 unit + 8 headless UI (Streamlit AppTest)
pip install -r requirements-dev.txt && pytest
```

To use Postgres, set `RISK_ENGINE_DB_URL=postgresql+psycopg://user:pass@host/db`.

## Quality & security

| Check | Tool | Result |
|---|---|---|
| Unit + UI tests | pytest + Streamlit AppTest | 44 tests, 99% coverage on `risk_engine` (gate: 90%) |
| Lint + docstrings | ruff (`E,F,I,B,UP,D1`) | clean |
| SAST | Bandit | clean |
| Dependencies | pip-audit | clean, except one **documented risk acceptance** ([`security/accepted-vulns.txt`](security/accepted-vulns.txt)) |
| Container | non-root user, healthcheck, localhost-only port binding | |

The Pillow exception is a small GRC example in its own right. Streamlit
1.65 pins `pillow<13`, so the patched version can't be installed. Rather than
turning the audit off, the exception records exposure (no user-supplied
images), an owner and a review date. Any *other* vulnerability still fails CI.

## Key takeaways

- **The SoA should be derived, not authored.** Once controls are linked to risks in a database, "why is A.8.12 applicable?" answers itself: it treats R-002, R-009 and R-010.
- **Residual risk needs a stated model.** If inherent minus residual can't be explained by a rule, it isn't auditable. Capping the reduction prevents "control stacking" from making risks vanish on paper.
- **Planned controls are not controls.** Giving them zero credit keeps residual risk honest about what's in place today.
- **Know the 2022 numbering.** For example, A.8.12 is *Data leakage prevention*, A.8.11 is *Data masking*, and A.8.16 is *Monitoring activities*. The 2022 revision cut 114 controls to 93 in 4 themes, and 11 of those are new (A.5.7 Threat intelligence, A.5.23 Cloud services, A.8.9 Configuration management, A.8.12 DLP, A.8.16 Monitoring, A.8.28 Secure coding, and others).
- **Accepting risk is a legitimate control decision,** as long as it's written down with an owner and a review date, like the Pillow exception.

See [docs/DESIGN-DECISIONS.md](docs/DESIGN-DECISIONS.md).

## Notes

Annex A control *titles* are listed for cross-referencing. The normative
control text is © ISO and isn't reproduced. Read ISO/IEC 27001:2022 and
27002:2022 for the requirements themselves.

## License

MIT
