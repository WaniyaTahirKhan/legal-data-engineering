"""streamlit run dashboard/app.py"""
from pathlib import Path

import duckdb
import streamlit as st

from queries import QUERIES

DATABASE = Path(__file__).resolve().parents[1] / "data/processed/legal_warehouse.duckdb"

st.set_page_config(page_title="Legal Analytics", layout="wide")
st.title("Law Firm Analytics")
st.caption("Fictional law firm. All data is synthetic.")

if not DATABASE.exists():
    st.error("No database yet. Run: python -m python.warehouse.build")
    st.stop()


@st.cache_data
def query(name, area=None):
    with duckdb.connect(str(DATABASE), read_only=True) as connection:
        parameters = {"area": area}
        return connection.execute(QUERIES[name], parameters).df()


@st.cache_data
def areas():
    with duckdb.connect(str(DATABASE), read_only=True) as connection:
        rows = connection.execute(
            "SELECT practice_area FROM DimPracticeArea ORDER BY 1").fetchall()
    return [r[0] for r in rows]


choice = st.sidebar.selectbox("Practice area", ["All", *areas()])
area = None if choice == "All" else choice

kpi = query("kpis", area).iloc[0]
a, b, c, d = st.columns(4)
a.metric("Invoiced", f"${kpi.invoiced / 1e6:,.1f}M")
b.metric("Outstanding", f"${kpi.outstanding / 1e6:,.1f}M")
c.metric("Open matters", f"{int(kpi.open_matters):,}")
d.metric("Billable hours", f"{kpi.billable_hours:,.0f}")

st.subheader("Billing by invoice month")
st.bar_chart(query("billing_by_month", area), x="month", y=["Paid", "Outstanding"])

left, right = st.columns(2)
with left:
    st.subheader("Matters by practice area")
    st.bar_chart(query("matters_by_area", area), x="Practice area", y="Matters", horizontal=True)
with right:
    st.subheader("Matters by status")
    st.bar_chart(query("matters_by_status", area), x="Status", y="Matters")

st.subheader("Top 10 clients by amount invoiced")
money = st.column_config.NumberColumn(format="dollar")
st.dataframe(query("top_clients", area), hide_index=True, width="stretch",
             column_config={"Invoiced": money, "Outstanding": money})

left, right = st.columns(2)
with left:
    st.subheader("Top 10 attorneys by billable hours")
    st.dataframe(query("top_attorneys", area), hide_index=True, width="stretch",
                 column_config={"Billable value": money})
with right:
    st.subheader("Matter activity by type")
    st.bar_chart(query("activity_by_type", area), x="Activity", y="Count")
