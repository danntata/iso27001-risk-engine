"""ISO-27001-Risk-Engine: Streamlit entry point.

Run with:  streamlit run streamlit_app.py
"""
import streamlit as st

from ui import common

st.set_page_config(page_title="ISO 27001 Risk Engine", page_icon="🛡️", layout="wide")
common.bootstrap()

pages = st.navigation(
    [
        st.Page("ui/dashboard.py", title="Dashboard", icon="📊", default=True),
        st.Page("ui/assets.py", title="Asset Manager", icon="🗄️"),
        st.Page("ui/risks.py", title="Risk Register", icon="⚠️"),
        st.Page("ui/soa.py", title="Controls & SoA", icon="✅"),
        st.Page("ui/method.py", title="Methodology", icon="📐"),
    ]
)
with st.sidebar:
    st.caption(f"Organisation: **{common.ORG}**")
    st.caption("ISO/IEC 27001:2022 · ISO/IEC 27005 · 5×5 matrix")
    if st.button("Reset demo data", help="Drop and re-seed the demo database"):
        common.reset_demo()
        st.rerun()
pages.run()
