import os
import sys

APP_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.dirname(APP_DIR)
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

import streamlit as st
from app.auth import authenticate_user, register_user
from app.database_creator import init_db
import app.citizen_dashboard as citizen_dashboard
import app.admin_dashboard as admin_dashboard
# Initialize DB
init_db()

def apply_login_style():

    st.markdown("""
    <style>

    /* =========================================
       TRUST & TECH LOGIN PAGE
       ========================================= */

    :root {
        --background: #DCEBFA;
        --navy: #0F172A;
        --navy-light: #1E293B;
        --cyan: #0EA5E9;
        --cyan-hover: #0284C7;
        --white: #FFFFFF;
        --text: #0F172A;
        --muted: #64748B;
        --border: #E2E8F0;
    }


    /* =========================================
       MAIN BACKGROUND
       ========================================= */

    .stApp,
    [data-testid="stAppViewContainer"] {

        background: var(--background) !important;

        color: var(--text) !important;
    }


    [data-testid="stMainBlockContainer"] {

        padding-top: 4rem !important;
        padding-bottom: 3rem !important;
    }


    /* =========================================
       TOP HEADER
       ========================================= */

    header[data-testid="stHeader"] {

        background: var(--background) !important;

        border-bottom:
            1px solid var(--border) !important;
    }


    [data-testid="stToolbar"] {

        background: transparent !important;
    }


    [data-testid="stToolbar"] button {

        color: var(--navy) !important;
    }


    /* =========================================
       SIDEBAR
       ========================================= */

    [data-testid="stSidebar"] {

        background: var(--navy) !important;

        border-right: none !important;
    }


    [data-testid="stSidebar"] p,
    [data-testid="stSidebar"] label {

        color: #CBD5E1 !important;
    }


    [data-testid="stSidebar"] div[data-baseweb="select"] > div {

        background: var(--navy-light) !important;

        border: 1px solid #334155 !important;

        border-radius: 10px !important;
    }


    [data-testid="stSidebar"] div[data-baseweb="select"] * {

        color: var(--white) !important;
    }


    /* =========================================
       LOGIN / REGISTER TITLE
       ========================================= */

    h1 {

        color: var(--navy) !important;

        font-weight: 800 !important;

        letter-spacing: -0.6px !important;
    }


    /* =========================================
       INPUT LABELS
       ========================================= */

    .stTextInput label {

        color: var(--navy) !important;

        font-weight: 600 !important;
    }


    /* =========================================
       INPUT BOXES
       ========================================= */

    .stTextInput input {

        background: var(--white) !important;

        color: var(--text) !important;

        border:
            1px solid #CBD5E1 !important;

        border-radius: 10px !important;

        padding: 0.7rem !important;
    }


    .stTextInput input::placeholder {

        color: #94A3B8 !important;
    }


    .stTextInput input:focus {

        border:
            1px solid var(--cyan) !important;

        box-shadow:
            0 0 0 1px var(--cyan) !important;
    }


    /* =========================================
       BUTTON
       ========================================= */

    .stButton > button {

        width: 100% !important;

        background: var(--cyan) !important;

        color: var(--white) !important;

        border: none !important;

        border-radius: 10px !important;

        font-weight: 700 !important;

        padding: 0.65rem 1rem !important;

        box-shadow:
            0 4px 12px
            rgba(14, 165, 233, 0.20) !important;

        transition: all 0.2s ease !important;
    }


    .stButton > button:hover {

        background: var(--cyan-hover) !important;

        transform: translateY(-1px) !important;

        box-shadow:
            0 6px 16px
            rgba(14, 165, 233, 0.28) !important;
    }


    /* =========================================
       ALERTS
       ========================================= */

    [data-testid="stAlert"] {

        border-radius: 10px !important;
    }


    /* =========================================
       CAPTION / TEXT
       ========================================= */

    .stCaption {

        color: var(--muted) !important;
    }


    p {

        color: #334155;
    }


    </style>
    """, unsafe_allow_html=True)

st.set_page_config(
    page_title="RoadWatch Login & Registration Portal",
    page_icon="🛣️",
    layout="wide"
)

apply_login_style()

# Initialize session state
if "authenticated" not in st.session_state:
    st.session_state.authenticated = False
    st.session_state.role = None
    st.session_state.username = None
    st.session_state.email = None

# If already logged in, show dashboard
if st.session_state.authenticated:
    if st.session_state.role == "citizen":
        citizen_dashboard.show_citizen_dashboard()(st.session_state.username, st.session_state.email)
    elif st.session_state.role == "admin":
        admin_dashboard.show_admin_dashboard()

else:
    # Toggle between Login and Register
    menu = st.sidebar.selectbox("Choose an option:", ["Login", "Register"])

    if menu == "Login":

        st.title("🔐 Secure Login & Registration Portal")

        login_input = st.text_input("Username or Email")
        password_input = st.text_input("Password", type="password")

        if st.button("Login"):
            success, user = authenticate_user(login_input, password_input)
            if success:
                username, email, role = user
                st.session_state.authenticated = True
                st.session_state.role = role
                st.session_state.username = username
                st.session_state.email = email
                st.success(f"✅ Welcome, {username}! Redirecting to {role} dashboard...")
                st.rerun()
            else:
                st.error("❌ Email or username and password not found. Please click 'Register'.")

    elif menu == "Register":
        st.title("📝 Create an Account")
        new_username = st.text_input("Choose a Username", placeholder="Enter your unique username")
        new_email = st.text_input("Enter your Email", placeholder="your.email@example.com")
        new_password = st.text_input("Create a Password", type="password", placeholder="Enter a strong password")
        confirm_password = st.text_input("Confirm Password", type="password", placeholder="Re-enter your password")

        if st.button("Register"):

            if not new_username or not new_email or not new_password or not confirm_password:

                st.error("⚠️ Please fill all fields.")

            elif new_password != confirm_password:

                st.error("❌ Passwords do not match.")

            else:

                success, msg = register_user(
                    new_username,
                    new_email,
                    new_password
                )

                if success:
                    st.success(msg)

                else:
                    st.error(msg)