import streamlit as st
from sqlalchemy import select

from risk_engine.annex_a import ANNEX_A_BY_ID, sort_key
from risk_engine.models import TREATMENTS, Asset, Control, Risk, Threat, Vulnerability
from risk_engine.register import risk_register
from risk_engine.scoring import IMPACT_LABELS, LIKELIHOOD_LABELS, AppliedControl, score
from risk_engine.suggest import suggest_controls
from ui.common import session, style_register

st.title("⚠️ Risk Register")

with session() as s:
    reg = risk_register(s)

f1, f2, f3 = st.columns(3)
depts = f1.multiselect("Department", sorted(reg["Department"].unique()))
levels = f2.multiselect("Residual level", ["Critical", "High", "Medium", "Low"])
only_over = f3.toggle("Only above appetite")
view = reg
if depts:
    view = view[view["Department"].isin(depts)]
if levels:
    view = view[view["Residual level"].isin(levels)]
if only_over:
    view = view[~view["Within appetite"]]

st.dataframe(style_register(view), hide_index=True, width="stretch", height=420)
st.download_button("⬇️ Export register (CSV)", view.to_csv(index=False), "risk_register.csv",
                   "text/csv")

st.divider()
st.subheader("➕ Assess a new risk")
st.caption("Pick a threat: controls are **auto-suggested** from its category and the residual "
           "score updates live as you change them.")

with session() as s:
    assets = {a.name: a.id for a in s.scalars(select(Asset).order_by(Asset.name))}
    threats = {t.name: (t.id, t.category) for t in s.scalars(select(Threat).order_by(Threat.name))}
    controls = {c.id: c for c in s.scalars(select(Control).where(Control.applicable))}

if not assets or not threats:
    st.info("Add at least one asset first.")
    st.stop()

a, b = st.columns(2)
asset_name = a.selectbox("Asset", list(assets))
threat_name = b.selectbox("Threat", list(threats))
category = threats[threat_name][1]
vuln = st.text_input("Vulnerability exploited", placeholder="e.g. No MFA on admin console")
a, b = st.columns(2)
lik = a.select_slider("Likelihood", options=range(1, 6), value=3,
                      format_func=lambda v: f"{v} · {LIKELIHOOD_LABELS[v]}")
imp = b.select_slider("Impact", options=range(1, 6), value=3,
                      format_func=lambda v: f"{v} · {IMPACT_LABELS[v]}")

suggested = [c for c in suggest_controls(category) if c in controls]
st.info(f"**Suggested for _{category}_:** " + ", ".join(
    f"A.{c} {ANNEX_A_BY_ID[c].title}" for c in suggested))
chosen = st.multiselect(
    "Treatment controls", sorted(controls, key=sort_key), default=suggested,
    format_func=lambda c: f"A.{c} {controls[c].title} [{controls[c].status}]")

preview = score(lik, imp, [AppliedControl(controls[c].effect, controls[c].status) for c in chosen])
m = st.columns(3)
m[0].metric("Inherent", f"{preview.inherent} · {preview.inherent_level}")
m[1].metric("Residual", f"{preview.residual} · {preview.residual_level}",
            delta=-(preview.inherent - preview.residual), delta_color="inverse")
m[2].metric("Within appetite", "Yes" if preview.within_appetite else "No")

a, b = st.columns(2)
owner = a.text_input("Risk owner*")
treatment = b.selectbox("Treatment option", TREATMENTS)
if st.button("Save risk", type="primary"):
    if not owner.strip():
        st.error("A risk owner is required (ISO 27001 clause 6.1.2 c).")
    else:
        with session() as s:
            asset = s.get(Asset, assets[asset_name])
            v = Vulnerability(asset=asset, description=vuln) if vuln.strip() else None
            risk = Risk(asset=asset, threat=s.get(Threat, threats[threat_name][0]),
                        vulnerability=v, likelihood=lik, impact=imp, owner=owner.strip(),
                        treatment=treatment, controls=[s.get(Control, c) for c in chosen])
            s.add(risk)
            s.commit()
            st.success(f"Saved {risk.ref}")
            st.rerun()
