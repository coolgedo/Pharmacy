import streamlit as st
import pandas as pd
import plotly.express as px
from db import get_conn

st.title("📊 لوحة التحكم")

as_of = st.date_input("عرض البيانات حتى تاريخ", value=pd.Timestamp.today())
conn = get_conn()

bank = pd.read_sql(
    "SELECT * FROM bank_transactions WHERE date <= ? ORDER BY date",
    conn, params=[str(as_of)],
)
bank_balance = bank["balance"].iloc[-1] if not bank.empty else 0

sales = pd.read_sql(
    "SELECT * FROM sales WHERE date <= ?", conn, params=[str(as_of)]
)
revenue = sales["revenue"].sum() if not sales.empty else 0
cogs = sales["cost"].sum() if not sales.empty else 0

inv = pd.read_sql("SELECT * FROM inventory", conn)
stock_value = (inv["qty"] * inv["unit_cost"]).sum() if not inv.empty else 0

sup = pd.read_sql("""
  SELECT s.id, s.name,
         COALESCE(SUM(i.amount - i.paid), 0) AS outstanding
  FROM suppliers s
  LEFT JOIN supplier_invoices i ON i.supplier_id = s.id
  GROUP BY s.id
""", conn)
sup_total = sup["outstanding"].sum() if not sup.empty else 0

c1, c2, c3, c4, c5 = st.columns(5)
c1.metric("🏦 رصيد البنك", f"{bank_balance:,.0f}")
c2.metric("💰 المبيعات", f"{revenue:,.0f}")
c3.metric("📉 تكلفة المبيعات", f"{cogs:,.0f}")
c4.metric("📦 المخزون", f"{stock_value:,.0f}")
c5.metric("🚚 مستحقات الموردين", f"{sup_total:,.0f}")

st.divider()

tab_bank, tab_sup, tab_inv, tab_sales = st.tabs(
    ["🏦 البنك", "🚚 الموردين", "📦 المخزون", "📈 المبيعات"]
)

with tab_bank:
    if not bank.empty:
        bank["date"] = pd.to_datetime(bank["date"])
        bank["month"] = bank["date"].dt.to_period("M").astype(str)
        monthly = bank.groupby("month")["balance"].last().reset_index()
        fig = px.line(
            monthly, x="month", y="balance",
            markers=True, title="تغير رصيد البنك شهرياً",
        )
        st.plotly_chart(fig, use_container_width=True)
        st.dataframe(bank, use_container_width=True)
    else:
        st.info("لا توجد بيانات بنكية")

with tab_sup:
    if not sup.empty:
        selected = st.selectbox("اختر مورداً", ["—"] + sup["name"].tolist())
        if selected != "—":
            sid = int(sup.loc[sup["name"] == selected, "id"].iloc[0])
            invs = pd.read_sql(
                "SELECT * FROM supplier_invoices WHERE supplier_id = ?",
                conn, params=[sid],
            )
            pays = pd.read_sql(
                "SELECT * FROM supplier_payments WHERE supplier_id = ?",
                conn, params=[sid],
            )
            st.subheader("الفواتير")
            st.dataframe(invs, use_container_width=True)
            st.subheader("المدفوعات")
            st.dataframe(pays, use_container_width=True)
    else:
        st.info("لا توجد بيانات موردين")

with tab_inv:
    if not inv.empty:
        st.dataframe(inv, use_container_width=True)
    else:
        st.info("لا توجد بيانات مخزون")

with tab_sales:
    if not sales.empty:
        sales["date"] = pd.to_datetime(sales["date"])
        sales["month"] = sales["date"].dt.to_period("M").astype(str)
        ms = sales.groupby("month")[["revenue", "cost"]].sum().reset_index()
        fig = px.bar(
            ms, x="month", y=["revenue", "cost"],
            barmode="group", title="المبيعات والتكلفة شهرياً",
        )
        st.plotly_chart(fig, use_container_width=True)
    else:
        st.info("لا توجد بيانات مبيعات")
