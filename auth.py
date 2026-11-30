import streamlit as st
import yaml
from yaml.loader import SafeLoader
import streamlit_authenticator as stauth

def login():
    if st.session_state.get("authentication_status"):
        return True

    with open("config.yaml") as f:
        config = yaml.load(f, Loader=SafeLoader)

    authenticator = stauth.Authenticate(
        config["credentials"],
        config["cookie"]["name"],
        config["cookie"]["key"],
        config["cookie"]["expiry_days"],
    )

    authenticator.login(location="main")

    if st.session_state.get("authentication_status"):
        st.session_state["authenticator"] = authenticator
        return True
    elif st.session_state.get("authentication_status") is False:
        st.error("اسم المستخدم أو كلمة المرور غير صحيحة")
    else:
        st.warning("يرجى إدخال اسم المستخدم وكلمة المرور")
    return False
