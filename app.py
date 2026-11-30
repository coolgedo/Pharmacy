import streamlit as st
from db import init_db
from auth import login

st.set_page_config(page_title="نظام إدارة الصيدلية", page_icon="💊", layout="wide")
init_db()

if not login():
    st.stop()

st.sidebar.success(f"👤 {st.session_state.get('name', 'صاحب الصيدلية')}")
st.session_state["authenticator"].logout(location="sidebar")

st.title("💊 نظام إدارة الصيدلية")
st.info("👈 استخدم الشريط الجانبي للتنقل بين لوحة التحكم ورفع الملفات")
