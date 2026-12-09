import pandas as pd
import streamlit as st

from risk_engine.scoring import (
    IMPACT_LABELS,
    LIKELIHOOD_LABELS,
    MAX_REDUCTION,
    RISK_APPETITE,
    STATUS_WEIGHT,
)

st.title("📐 Methodology")
st.markdown(f"""
This engine follows the **ISO/IEC 27005** risk process that ISO/IEC 27001:2022 clause 6.1.2
requires: identify (asset × threat × vulnerability), analyse (likelihood × impact), evaluate
(against appetite), then treat (Annex A controls, recorded in the SoA, clause 6.1.3).

**Risk value** = Likelihood (1-5) × Impact (1-5). Bands: Low 1-4 · Medium 5-9 · High 10-16 ·
Critical 20-25. **Risk appetite:** residual ≤ {RISK_APPETITE}; anything above must be treated.

**Residual risk:** each applicable control reduces one dimension according to its ISO/IEC 27002
control type: *preventive* → likelihood, *detective/corrective* → impact. The credit depends on
implementation status ({", ".join(f"{k} = {v}" for k, v in STATUS_WEIGHT.items())}); credits are
summed, rounded down and **capped at {MAX_REDUCTION} levels** per dimension, and no dimension
drops below 1. Planned controls give no credit: residual risk reflects what is *in place today*.
""")
a, b = st.columns(2)
a.table(pd.DataFrame({"Likelihood": LIKELIHOOD_LABELS}))
b.table(pd.DataFrame({"Impact": IMPACT_LABELS}))
