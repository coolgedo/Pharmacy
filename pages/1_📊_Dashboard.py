import streamlit as st
import pandas as pd
import plotly.express as px
from db import get_conn

st.set_page_config(page_title="لوحة تحكم الدكتورة", layout="wide")

# --- تنسيق عام للصفحة (شكل احترافي) ---
st.markdown("""
    <style>
    .main-title { text-align: right; color: #004d40; font-family: 'Arial'; }
    .metric-box { background-color: #f8f9fa; border: 1px solid #e0e0e0; border-radius: 10px; padding: 15px; text-align: center; margin: 5px; }
    .metric-title { color: #555; font-size: 14px; margin-bottom: 5px; }
    .metric-value { color: #000; font-size: 22px; font-weight: bold; }
    .alert-box { background-color: #fff3e0; border: 1px solid #ffe0b2; border-radius: 10px; padding: 20px; text-align: right; margin-bottom: 20px; }
    .alert-title { color: #e65100; font-size: 18px; font-weight: bold; }
    .alert-value { color: #000; font-size: 32px; font-weight: bold; }
    </style>
""", unsafe_allow_html=True)

# --- الهيدر (اللوجو والاسم والتاريخ) ---
col1, col2, col3 = st.columns([1, 2, 1])
with col2:
    st.markdown("<h1 class='main-title'>💊 صيدلية Prime</h1>", unsafe_allow_html=True)
    st.markdown(f"<p style='text-align: right; color: #777;'>لوحة المالية - {pd.Timestamp.today().strftime('%A, %d %B %Y')}</p>", unsafe_allow_html=True)

# --- رفع الملف (شكل الشريط اللي فوق) ---
st.markdown("---")
with st.expander("⬆️ إضافة حركة / رفع ملف", expanded=False):
    uploaded_file = st.file_uploader("اختر ملف الإكسيل", type=["xlsx", "xls"], label_visibility="collapsed")

# --- جلب البيانات من قاعدة البيانات ---
conn = get_conn()
as_of = str(pd.Timestamp.today().date())

# 1. حساب الأرقام
bank = pd.read_sql(f"SELECT * FROM bank_transactions WHERE date <= '{as_of}'", conn)
bank_balance = bank["balance"].iloc[-1] if not bank.empty else 0

sales = pd.read_sql(f"SELECT * FROM sales WHERE date <= '{as_of}'", conn)
revenue = sales["revenue"].sum() if not sales.empty else 0
cogs = sales["cost"].sum() if not sales.empty else 0

inv = pd.read_sql("SELECT * FROM inventory", conn)
stock_value = (inv["qty"] * inv["unit_cost"]).sum() if not inv.empty else 0

sup = pd.read_sql("SELECT SUM(amount - paid) as total FROM supplier_invoices", conn)
sup_total = sup["total"].iloc[0] if not sup.empty and pd.notna(sup["total"].iloc[0]) else 0

# --- الشريط البرتقالي (التنبيه) ---
if sup_total > 0 or bank_balance < 0:
    st.markdown(f"""
    <div class='alert-box'>
        <div style='text-align: right; color: #777;'>المطلوب سداده في الفترة القادمة</div>
        <div class='alert-value' style='text-align: left;'>د.ك {sup_total:,.2f}</div>
        <div style='text-align: right; margin-top: 10px; color: #555;'>
            موردين: د.ك {sup_total:,.2f} &nbsp;|&nbsp; رواتب: د.ك 0.00 &nbsp;|&nbsp; مصروفات: د.ك 0.00 &nbsp;|&nbsp; أخرى: د.ك 0.00
            <br><b>رصيد البنك الآن يعطي: {'لا يوجد عجز' if bank_balance >= sup_total else 'يوجد عجز'}</b>
        </div>
    </div>
    """, unsafe_allow_html=True)

# --- المربعات الخمسة (الخلاصة) ---
st.markdown("<h3 style='text-align: right;'>📌 الخلاصة المالية</h3>", unsafe_allow_html=True)

c1, c2, c3, c4, c5 = st.columns(5)

# بنعمل دالة صغيرة عشان نرسم المربع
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
draw_metric(c1, "الالتزامات (مستحق الشهر القادم)", sup_total) # تكرار كمثال

st.markdown("---")

# --- الجزء السفلي (التبويبات والتفاصيل) ---
tab_bank, tab_sales, tab_sup, tab_inv = st.tabs(["🏦 البنك", "📈 المبيعات", "🚚 الموردين", "📦 المخزون"])

with tab_bank:
    st.subheader("حركة البنك - سنة 2026")
    if not bank.empty:
        bank['date'] = pd.to_datetime(bank['date'])
        bank['month'] = bank['date'].dt.strftime('%B')
        
        # رسم المربعات (الزي في الصورة)
        cols = st.columns(6)
        months = ['يناير', 'فبراير', 'مارس', 'أبريل', 'مايو', 'يونيو', 'يوليو', 'أغسطس', 'سبتمبر', 'أكتوبر', 'نوفمبر', 'ديسمبر']
        
        # جلب رصيد كل شهر
        for i, m in enumerate(months):
            m_data = bank[bank['month'] == m] # افترض إن الأسماء بالإنجليزي
            val = m_data['balance'].iloc[-1] if not m_data.empty else 0
            with cols[i % 6]:
                st.markdown(f"""
                <div style='background-color: #f8f9fa; border: 1px solid #ddd; border-radius: 8px; padding: 10px; text-align: center; margin-bottom: 10px;'>
                    <div style='color: #555; font-size: 12px;'>{m}</div>
                    <div style='font-weight: bold; font-size: 16px;'>د.ك {val:,.0f}</div>
                </div>
                """, unsafe_allow_html=True)
    else:
        st.info("لا توجد بيانات بنكية.")

with tab_sales:
    st.subheader("المبيعات")
    if not sales.empty:
        st.dataframe(sales, use_container_width=True)
    else:
        st.info("لا توجد مبيعات.")

with tab_sup:
    st.subheader("تفاصيل الموردين")
    if not sup.empty:
        st.dataframe(sup, use_container_width=True)
    else:
        st.info("لا توجد بيانات.")

with tab_inv:
    st.subheader("تفاصيل المخزون")
    if not inv.empty:
        st.dataframe(inv, use_container_width=True)
    else:
        st.info("لا يوجد مخزون.")

conn.close()
