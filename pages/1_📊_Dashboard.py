import streamlit as st
import pandas as pd
import plotly.express as px
from db import get_conn, get_bank_balance, get_supplier_totals

st.set_page_config(page_title="لوحة تحكم الدكتورة", layout="wide")
st.title("📊 خلاصة الحسابات (لوحة تحكم الدكتورة)")

# اختيار التاريخ
as_of = st.date_input("عرض البيانات حتى تاريخ", value=pd.Timestamp.today())

conn = get_conn()

# 1. حساب رصيد البنك
bank_balance = get_bank_balance(conn, str(as_of))

# 2. حساب المبيعات (بنقراها من جدول المبيعات)
sales = pd.read_sql("SELECT * FROM sales WHERE date <= ?", conn, params=[str(as_of)])
revenue = sales["revenue"].sum() if not sales.empty else 0
cogs = sales["cost"].sum() if not sales.empty else 0

# 3. حساب المخزون
inv = pd.read_sql("SELECT * FROM inventory", conn)
stock_value = (inv["qty"] * inv["unit_cost"]).sum() if not inv.empty else 0

# 4. حساب مستحقات الموردين
sup_total = get_supplier_totals(conn)

# --- عرض الخلاصة (اللي الدكتورة هتشوفه) ---
st.markdown("### 📌 الخلاصة المالية")
c1, c2, c3, c4, c5 = st.columns(5)
c1.metric("🏦 رصيد البنك", f"{bank_balance:,.2f}")
c2.metric("💰 إجمالي المبيعات", f"{revenue:,.2f}")
c3.metric("📉 تكلفة المبيعات", f"{cogs:,.2f}")
c4.metric("📦 قيمة المخزون", f"{stock_value:,.2f}")
c5.metric("🚚 مستحقات الموردين", f"{sup_total:,.2f}")

st.divider()

# --- التفاصيل (Drill-down) ---
tab_bank, tab_sales, tab_sup = st.tabs(["🏦 حركة البنك", "📈 تفاصيل المبيعات", "🚚 الموردين"])

with tab_bank:
    st.subheader("كشف حساب البنك")
    bank = pd.read_sql("SELECT * FROM bank_transactions WHERE date <= ? ORDER BY date DESC", conn, params=[str(as_of)])
    if not bank.empty:
        st.dataframe(bank, use_container_width=True)
    else:
        st.info("لا توجد حركات بنكية حتى هذا التاريخ")

with tab_sales:
    st.subheader("تفاصيل المبيعات اليومية")
    if not sales.empty:
        st.dataframe(sales, use_container_width=True)
        # رسم بياني
        sales['date'] = pd.to_datetime(sales['date'])
        fig = px.bar(sales, x="date", y=["revenue", "cost"], barmode="group", title="المبيعات والتكلفة")
        st.plotly_chart(fig, use_container_width=True)
    else:
        st.info("لا توجد مبيعات مسجلة")

with tab_sup:
    st.subheader("الموردين والمستحقات")
    sup = pd.read_sql("""
        SELECT s.name as "اسم المورد", SUM(i.amount - i.paid) as "المتبقي عليه"
        FROM suppliers s
        JOIN supplier_invoices i ON i.supplier_id = s.id
        GROUP BY s.id
    """, conn)
    if not sup.empty:
        st.dataframe(sup, use_container_width=True)
    else:
        st.info("لا توجد بيانات موردين")

conn.close()
