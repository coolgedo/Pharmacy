import streamlit as st
import pandas as pd
import plotly.express as px
from db import get_conn

st.set_page_config(page_title="لوحة تحكم الصيدلية", layout="wide")

# --- تنسيق CSS عشان الشكل يبقى زي الصورة بالظبط ---
st.markdown("""
    <style>
    .main-title { text-align: right; color: #004d40; font-family: 'Arial'; font-weight: bold; }
    .metric-box { background-color: #f8f9fa; border: 1px solid #e0e0e0; border-radius: 10px; padding: 15px; text-align: center; margin: 5px; }
    .metric-title { color: #555; font-size: 14px; margin-bottom: 5px; }
    .metric-value { color: #000; font-size: 22px; font-weight: bold; }
    .month-box { background-color: #f8f9fa; border: 1px solid #ddd; border-radius: 8px; padding: 10px; text-align: center; margin-bottom: 10px; }
    .month-title { color: #555; font-size: 12px; }
    .month-value { font-weight: bold; font-size: 16px; }
    </style>
""", unsafe_allow_html=True)

# --- الهيدر ---
col1, col2 = st.columns([1, 4])
with col1:
    st.markdown("<h2 class='main-title'>💊 صيدلية Prime</h2>", unsafe_allow_html=True)
    st.markdown(f"<p style='text-align: right; color: #777;'>لوحة المالية - {pd.Timestamp.today().strftime('%Y/%m/%d')}</p>", unsafe_allow_html=True)

# --- شريط الرفع ---
with st.expander("⬆️ إضافة حركة / رفع ملف", expanded=False):
    st.write("انتقل إلى صفحة الرفع من القائمة الجانبية لإضافة ملفات جديدة.")

st.divider()

# --- جلب البيانات من قاعدة البيانات ---
conn = get_conn()
as_of = str(pd.Timestamp.today().date())

# 1. البنك
bank = pd.read_sql(f"SELECT * FROM bank_transactions WHERE date <= '{as_of}' ORDER BY date", conn)
bank_balance = bank["balance"].iloc[-1] if not bank.empty else 0

# 2. المبيعات
sales = pd.read_sql(f"SELECT * FROM sales WHERE date <= '{as_of}'", conn)
revenue = sales["revenue"].sum() if not sales.empty else 0
cogs = sales["cost"].sum() if not sales.empty else 0

# 3. المخزون
inv = pd.read_sql("SELECT * FROM inventory", conn)
stock_value = (inv["qty"] * inv["unit_cost"]).sum() if not inv.empty else 0

# 4. الموردين
sup = pd.read_sql("SELECT SUM(amount - paid) as total FROM supplier_invoices", conn)
sup_total = sup["total"].iloc[0] if not sup.empty and pd.notna(sup["total"].iloc[0]) else 0

# --- المربعات الخمسة (الخلاصة) ---
st.markdown("<h3 style='text-align: right;'>📌 الخلاصة المالية</h3>", unsafe_allow_html=True)

c1, c2, c3, c4, c5 = st.columns(5)

def draw_metric(col, title, value, is_active=False):
    color = "#004d40" if is_active else "#000"
    bg = "#e0f2f1" if is_active else "#f8f9fa"
    col.markdown(f"""
    <div class='metric-box' style='background-color: {bg}; border-color: {"#004d40" if is_active else "#e0e0e0"};'>
        <div class='metric-title'>{title}</div>
        <div class='metric-value' style='color: {color};'>د.ك {value:,.2f}</div>
    </div>
    """, unsafe_allow_html=True)

draw_metric(c1, "البنك (الرصيد الحالي)", bank_balance, is_active=True)
draw_metric(c2, "المخزون (القيمة الحالية)", stock_value)
draw_metric(c3, "الموردين (المستحق عليهم)", sup_total)
draw_metric(c4, "الرواتب (رواتب هذا الشهر)", 0)
draw_metric(c5, "المصروفات (مصروفات هذا الشهر)", 0)

st.divider()

# --- التبويبات السفلية ---
tab_bank, tab_sales, tab_sup, tab_inv = st.tabs(["🏦 البنك", "📈 المبيعات", "🚚 الموردين", "📦 المخزون"])

with tab_bank:
    st.subheader("حركة البنك - سنة 2026")
    if not bank.empty:
        bank['date'] = pd.to_datetime(bank['date'])
        bank['month_num'] = bank['date'].dt.month
        
        cols = st.columns(6)
        months = [
            (1, 'يناير'), (2, 'فبراير'), (3, 'مارس'), (4, 'أبريل'), 
            (5, 'مايو'), (6, 'يونيو'), (7, 'يوليو'), (8, 'أغسطس'), 
            (9, 'سبتمبر'), (10, 'أكتوبر'), (11, 'نوفمبر'), (12, 'ديسمبر')
        ]
        
        for i, (m_num, m_name) in enumerate(months):
            m_data = bank[bank['month_num'] == m_num]
            val = m_data['balance'].iloc[-1] if not m_data.empty else 0
            with cols[i % 6]:
                st.markdown(f"""
                <div class='month-box'>
                    <div class='month-title'>{m_name}</div>
                    <div class='month-value'>د.ك {val:,.0f}</div>
                </div>
                """, unsafe_allow_html=True)
    else:
        st.info("لا توجد بيانات بنكية.")

with tab_sales:
    st.subheader("تفاصيل المبيعات")
    if not sales.empty:
        st.dataframe(sales, use_container_width=True)
    else:
        st.info("لا توجد مبيعات.")

with tab_sup:
    st.subheader("تفاصيل الموردين")
    if not sup.empty:
        st.dataframe(sup, use_container_width=True)
    else:
        st.info("لا توجد بيانات موردين.")

with tab_inv:
    st.subheader("تفاصيل المخزون")
    if not inv.empty:
        st.dataframe(inv, use_container_width=True)
    else:
        st.info("لا يوجد مخزون.")

conn.close()
