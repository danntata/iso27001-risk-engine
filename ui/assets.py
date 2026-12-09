import streamlit as st
from sqlalchemy.exc import IntegrityError

from risk_engine.models import ASSET_TYPES, DEPARTMENTS, Asset
from risk_engine.register import asset_table
from ui.common import session

st.title("🗄️ Asset Manager")
st.caption("Inventory of information and other associated assets (Annex A 5.9).")

with session() as s:
    df = asset_table(s)
st.dataframe(df, hide_index=True, width="stretch",
             column_config={"Criticality": st.column_config.ProgressColumn(
                 min_value=0, max_value=5, format="%d")})

tab_add, tab_edit = st.tabs(["➕ Add asset", "✏️ Edit / delete asset"])

with tab_add, st.form("add_asset", clear_on_submit=True):
    a, b = st.columns(2)
    name = a.text_input("Name*")
    owner = b.text_input("Owner*")
    a_type = a.selectbox("Type", ASSET_TYPES)
    dept = b.selectbox("Department", DEPARTMENTS)
    crit = st.slider("Criticality", 1, 5, 3)
    desc = st.text_area("Description")
    if st.form_submit_button("Add asset", type="primary"):
        if not name.strip() or not owner.strip():
            st.error("Name and owner are required.")
        else:
            try:
                with session() as s:
                    s.add(Asset(name=name.strip(), type=a_type, department=dept,
                                owner=owner.strip(), criticality=crit, description=desc))
                    s.commit()
                st.success(f"Added {name}")
                st.rerun()
            except IntegrityError:
                st.error("An asset with that name already exists.")

with tab_edit:
    if df.empty:
        st.info("No assets yet.")
    else:
        choice = st.selectbox("Asset", df["ID"], format_func=lambda i: df.set_index("ID").loc[
            i, "Name"])
        with session() as s:
            asset = s.get(Asset, int(choice))
            with st.form("edit_asset"):
                a, b = st.columns(2)
                owner = a.text_input("Owner", asset.owner)
                crit = b.slider("Criticality", 1, 5, asset.criticality)
                dept = a.selectbox("Department", DEPARTMENTS,
                                   index=DEPARTMENTS.index(asset.department))
                a_type = b.selectbox("Type", ASSET_TYPES, index=ASSET_TYPES.index(asset.type))
                desc = st.text_area("Description", asset.description)
                save, delete = st.columns(2)
                if save.form_submit_button("Save changes", type="primary"):
                    asset.owner, asset.criticality, asset.department = owner, crit, dept
                    asset.type, asset.description = a_type, desc
                    s.commit()
                    st.rerun()
                if delete.form_submit_button(f"Delete (and its {len(asset.risks)} risks)"):
                    s.delete(asset)
                    s.commit()
                    st.rerun()
