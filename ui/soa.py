import streamlit as st
from sqlalchemy import select

from risk_engine.annex_a import sort_key
from risk_engine.models import CONTROL_STATUSES, Control
from risk_engine.soa import build_soa, soa_summary, soa_to_excel, validate_soa
from ui.common import ORG, session

st.title("✅ Controls & Statement of Applicability")

with session() as s:
    soa = build_soa(s)
    issues = validate_soa(s)
summary = soa_summary(soa)

c = st.columns(5)
c[0].metric("Annex A controls", summary["total"])
c[1].metric("Applicable", summary["applicable"])
c[2].metric("Excluded", summary["excluded"])
c[3].metric("Implemented", summary["implemented"])
c[4].metric("Partial / Planned", f"{summary['partial']} / {summary['planned']}")

a, b, _ = st.columns([1, 1, 3])
a.download_button("⬇️ Export SoA (Excel)", soa_to_excel(soa, ORG),
                  "statement_of_applicability.xlsx",
                  "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                  type="primary")
b.download_button("⬇️ Export SoA (CSV)", soa.to_csv(index=False), "statement_of_applicability.csv",
                  "text/csv")

st.subheader("🔍 Consistency checks")
if not issues:
    st.success("No issues: every exclusion is justified and no excluded control treats a risk.")
for i in issues:
    (st.error if i.severity == "Nonconformity" else st.warning)(
        f"**A.{i.control}** · {i.severity}: {i.message}")

st.subheader("Statement of Applicability")
theme = st.segmented_control("Theme", ["All", "Organizational", "People", "Physical",
                                       "Technological"], default="All")
view = soa if theme in (None, "All") else soa[soa["Theme"] == theme]
st.dataframe(view, hide_index=True, width="stretch", height=420)

st.subheader("✏️ Update control status")
with session() as s:
    ctrls = sorted(s.scalars(select(Control)), key=lambda c: sort_key(c.id))
    cid = st.selectbox("Control", [c.id for c in ctrls],
                       format_func=lambda i: f"A.{i} {s.get(Control, i).title}")
    ctrl = s.get(Control, cid)
    with st.form("edit_control"):
        a, b = st.columns(2)
        applicable = a.toggle("Applicable", ctrl.applicable)
        status = b.selectbox("Implementation status", CONTROL_STATUSES,
                             index=CONTROL_STATUSES.index(ctrl.status))
        reason = st.text_input("Inclusion reason (besides risk treatment)", ctrl.inclusion_reason)
        excl = st.text_area("Justification for exclusion", ctrl.exclusion_justification)
        if st.form_submit_button("Save", type="primary"):
            if not applicable and not excl.strip():
                st.error("An excluded control needs a justification (clause 6.1.3 d).")
            else:
                ctrl.applicable, ctrl.status = applicable, status
                ctrl.inclusion_reason, ctrl.exclusion_justification = reason, excl
                s.commit()
                st.rerun()
