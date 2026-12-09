import plotly.express as px
import streamlit as st

from risk_engine.register import department_heatmap, matrix_counts, risk_register
from risk_engine.scoring import LEVEL_COLOURS, RISK_APPETITE
from risk_engine.soa import build_soa, soa_summary
from ui.common import matrix_figure, session, style_register

st.title("📊 Risk Dashboard")

with session() as s:
    reg = risk_register(s)
    soa = soa_summary(build_soa(s))

if reg.empty:
    st.info("No risks yet: add some in the Risk Register.")
    st.stop()

hi_inh = int(reg["Inherent level"].isin(["High", "Critical"]).sum())
hi_res = int(reg["Residual level"].isin(["High", "Critical"]).sum())
over = int((~reg["Within appetite"]).sum())
impl_pct = round(100 * soa["implemented"] / soa["applicable"])

c = st.columns(5)
c[0].metric("Risks in register", len(reg))
c[1].metric("High/Critical (inherent)", hi_inh)
c[2].metric("High/Critical (residual)", hi_res, delta=hi_res - hi_inh, delta_color="inverse")
c[3].metric("Above appetite (>9)", over)
c[4].metric("Annex A implemented", f"{impl_pct}%", help=f"{soa['implemented']}/{soa['applicable']}")

left, right = st.columns(2)
left.plotly_chart(matrix_figure(matrix_counts(reg), "Inherent risk (before controls)"),
                  width="stretch")
right.plotly_chart(matrix_figure(matrix_counts(reg, residual=True),
                                 "Residual risk (after controls)"), width="stretch")

st.subheader("Residual risk by department")
hm = department_heatmap(reg)
fig = px.bar(hm.reset_index().melt(id_vars="Department", var_name="Level", value_name="Risks"),
             x="Risks", y="Department", color="Level", orientation="h",
             color_discrete_map=LEVEL_COLOURS,
             category_orders={"Level": ["Low", "Medium", "High", "Critical"]})
fig.update_layout(height=320, margin={"l": 10, "r": 10, "t": 10, "b": 10})
st.plotly_chart(fig, width="stretch")

st.subheader(f"Top risks above appetite (residual > {RISK_APPETITE})")
top = reg[~reg["Within appetite"]].sort_values("Residual", ascending=False)
cols = ["Ref", "Asset", "Threat", "Inherent", "Inherent level", "Controls", "Residual",
        "Residual level", "Owner"]
st.dataframe(style_register(top[cols]), hide_index=True, width="stretch")
