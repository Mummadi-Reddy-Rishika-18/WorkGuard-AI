
import os
import uuid

from streamlit_flow import streamlit_flow
from streamlit_flow.elements import StreamlitFlowNode, StreamlitFlowEdge
from streamlit_flow.state import StreamlitFlowState
from streamlit_flow.layouts import ManualLayout
from datetime import date
from io import BytesIO

import pandas as pd
import plotly.express as px
import requests
import streamlit as st


# ============================================================
# 1. APP CONFIGURATION
# ============================================================

st.set_page_config(
    page_title="WorkGuard AI",
    page_icon="🛡️",
    layout="wide",
    initial_sidebar_state="expanded",
)

try:
    SECRET_API_URL = st.secrets.get("DJANGO_API_URL", "")
except Exception:
    SECRET_API_URL = ""

API_BASE = (
    SECRET_API_URL
    or os.getenv("DJANGO_API_URL", "http://127.0.0.1:8000")
).rstrip("/")

API = f"{API_BASE}/api"


# ============================================================
# WORKGUARD DESIGN SYSTEM
# ============================================================

st.markdown(
    """
    <style>
    @import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700&family=Manrope:wght@500;600;700;800&display=swap');

    :root {
        --wg-ink: #17251f;
        --wg-muted: #718078;
        --wg-paper: #f6f7f2;
        --wg-panel: #ffffff;
        --wg-line: #e5e9e2;
        --wg-green: #c8f169;
        --wg-green-dark: #263b2f;
        --wg-soft: #edf3e8;
    }

    html, body, [class*="css"] {
        font-family: 'DM Sans', sans-serif;
        color: var(--wg-ink);
    }
    .stApp {
        background:
            radial-gradient(circle at 88% 2%, rgba(200,241,105,.13), transparent 25rem),
            var(--wg-paper);
    }
    [data-testid="stHeader"] { background: rgba(246,247,242,.86); }
    [data-testid="stMainBlockContainer"] {
        max-width: 1480px;
        padding-top: 2.1rem;
        padding-bottom: 3rem;
    }

    /* Sidebar */
    [data-testid="stSidebar"] {
        background: #17251f;
        border-right: 1px solid rgba(255,255,255,.07);
    }
    [data-testid="stSidebar"] > div:first-child { padding-top: 1.5rem; }
    [data-testid="stSidebar"] * { color: #eaf0e9; }
    [data-testid="stSidebar"] [data-testid="stMarkdownContainer"] p {
        color: #a9b8ad;
    }
    [data-testid="stSidebar"] [role="radiogroup"] { gap: .35rem; }
    [data-testid="stSidebar"] [role="radiogroup"] label {
        border-radius: 10px;
        padding: .55rem .7rem;
        transition: background .18s ease;
    }
    [data-testid="stSidebar"] [role="radiogroup"] label:hover {
        background: rgba(255,255,255,.08);
    }
    [data-testid="stSidebar"] [role="radiogroup"] label:has(input:checked) {
        background: rgba(200,241,105,.15);
        border: 1px solid rgba(200,241,105,.25);
    }
    [data-testid="stSidebar"] [role="radiogroup"] label:has(input:checked) p {
        color: #d8f79b;
        font-weight: 700;
    }
    [data-testid="stSidebar"] hr { border-color: rgba(255,255,255,.12); }

    /* Typography and page hierarchy */
    h1, h2, h3, h4 {
        font-family: 'Manrope', sans-serif !important;
        color: var(--wg-ink) !important;
        letter-spacing: -.035em;
    }
    h1 { font-size: clamp(1.9rem, 3vw, 2.55rem) !important; font-weight: 800 !important; }
    h2 { font-size: 1.45rem !important; font-weight: 750 !important; }
    h3 { font-size: 1.08rem !important; font-weight: 750 !important; }
    [data-testid="stCaptionContainer"] p { color: var(--wg-muted); }

    /* Metric cards */
    [data-testid="stMetric"] {
        background: var(--wg-panel);
        border: 1px solid var(--wg-line);
        border-radius: 16px;
        padding: 1.15rem 1.25rem;
        box-shadow: 0 5px 18px rgba(23,37,31,.035);
        min-height: 116px;
    }
    [data-testid="stMetricLabel"] p {
        color: var(--wg-muted) !important;
        font-size: .78rem !important;
        font-weight: 700 !important;
        text-transform: uppercase;
        letter-spacing: .065em;
    }
    [data-testid="stMetricValue"] {
        color: var(--wg-ink) !important;
        font-family: 'Manrope', sans-serif;
        font-weight: 800;
        font-size: 1.9rem;
    }
    [data-testid="stMetricDelta"] { font-size: .78rem; }

    /* Inputs and controls */
    .stTextInput input, .stNumberInput input, .stDateInput input,
    .stTimeInput input, .stTextArea textarea,
    [data-baseweb="select"] > div {
        background: #fff !important;
        border: 1px solid #dfe6dc !important;
        border-radius: 10px !important;
        min-height: 42px;
    }
    .stTextInput input:focus, .stNumberInput input:focus,
    .stTextArea textarea:focus {
        border-color: #8cab60 !important;
        box-shadow: 0 0 0 3px rgba(200,241,105,.22) !important;
    }
    .stButton > button, .stDownloadButton > button,
    .stFormSubmitButton > button {
        border-radius: 10px;
        min-height: 42px;
        font-weight: 700;
        border: 1px solid #dce4d9;
        transition: transform .15s ease, box-shadow .15s ease;
    }
    .stButton > button:hover, .stDownloadButton > button:hover {
        transform: translateY(-1px);
        box-shadow: 0 7px 18px rgba(23,37,31,.09);
        border-color: #a8bf8d;
    }
    .stButton > button[kind="primary"],
    .stFormSubmitButton > button[kind="primary"] {
        background: var(--wg-green) !important;
        color: #1b2b20 !important;
        border: 1px solid var(--wg-green) !important;
    }

    /* Tabs, tables, expanders and charts */
    .stTabs [data-baseweb="tab-list"] {
        gap: .4rem;
        border-bottom: 1px solid var(--wg-line);
    }
    .stTabs [data-baseweb="tab"] {
        border-radius: 9px 9px 0 0;
        padding: .7rem 1rem;
        font-weight: 700;
    }
    .stTabs [aria-selected="true"] {
        color: #263b2f !important;
        border-bottom: 3px solid #9bc64c !important;
    }
    [data-testid="stDataFrame"], [data-testid="stTable"] {
        border: 1px solid var(--wg-line);
        border-radius: 13px;
        overflow: hidden;
        background: #fff;
    }
    [data-testid="stExpander"] {
        background: #fff;
        border: 1px solid var(--wg-line);
        border-radius: 12px;
    }
    [data-testid="stAlert"] { border-radius: 11px; }
    hr { border-color: var(--wg-line) !important; margin: 1.5rem 0 !important; }

    /* Forms and login */
    [data-testid="stForm"] {
        background: #fff;
        border: 1px solid var(--wg-line);
        border-radius: 15px;
        padding: 1.1rem 1.25rem;
    }
    [data-testid="stPlotlyChart"] {
        background: #fff;
        border: 1px solid var(--wg-line);
        border-radius: 15px;
        padding: .4rem;
    }
    @media (max-width: 760px) {
        [data-testid="stMainBlockContainer"] {
            padding: 1.2rem 1rem 2rem;
        }
        [data-testid="stMetric"] { padding: .85rem; }
        [data-testid="stMetricValue"] { font-size: 1.5rem; }
    }
    </style>
    """,
    unsafe_allow_html=True,
)



# ============================================================
# 2. SESSION STATE
# ============================================================

DEFAULT_STATE = {
    "token": "",
    "user": {},
    "page": "Dashboard",
    "notifications": [],
    "workflow_steps": [],
    "workflow_results": [],
}

for key, value in DEFAULT_STATE.items():
    if key not in st.session_state:
        st.session_state[key] = value


# ============================================================
# 3. API HELPERS
# ============================================================

def api_request(method, endpoint, data=None, files=None, params=None):
    """Send an authenticated request to the existing Django API."""

    headers = {}

    if st.session_state.token:
        headers["Authorization"] = f"Token {st.session_state.token}"

    url = f"{API}/{endpoint.lstrip('/')}"

    try:
        response = requests.request(
            method=method,
            url=url,
            headers=headers,
            json=data if files is None else None,
            data=data if files is not None else None,
            files=files,
            params=params,
            timeout=30,
        )
    except requests.exceptions.ConnectionError:
        raise RuntimeError(
            f"Cannot connect to Django at {API_BASE}. "
            "Start the Django backend and check DJANGO_API_URL."
        )
    except requests.exceptions.Timeout:
        raise RuntimeError("The Django server took too long to respond.")
    except requests.exceptions.RequestException as error:
        raise RuntimeError(str(error))

    if response.status_code == 401:
        st.session_state.token = ""
        st.session_state.user = {}
        raise RuntimeError("Your session has expired. Please log in again.")

    if not response.ok:
        try:
            payload = response.json()
            message = (
                payload.get("detail")
                or payload.get("error")
                or payload.get("message")
                or str(payload)
            )
        except Exception:
            message = response.text or response.reason

        raise RuntimeError(
            f"HTTP {response.status_code}: {message}"
        )

    content_type = response.headers.get("Content-Type", "")

    if "application/json" in content_type:
        return response.json()

    return response


def get_data(endpoint, key=None):
    result = api_request("GET", endpoint)

    if key:
        return result.get(key, [])

    return result


def notify(message, kind="success"):
    st.session_state.notifications.insert(
        0,
        {
            "message": message,
            "kind": kind,
            "time": pd.Timestamp.now().strftime("%d-%m-%Y %I:%M %p"),
        },
    )

    st.session_state.notifications = (
        st.session_state.notifications[:100]
    )


def show_error(error):
    st.error(str(error))


def money(value):
    try:
        return f"₹{float(value):,.2f}"
    except (TypeError, ValueError):
        return "₹0.00"


def dataframe(records):
    if not records:
        st.info("No records found.")
        return

    st.dataframe(
        pd.DataFrame(records),
        use_container_width=True,
        hide_index=True,
    )


def load_all_data():
    """Load the main Django API resources."""

    endpoints = {
        "dashboard": ("dashboard/stats/", None),
        "analytics": ("dashboard/analytics/", None),
        "employees": ("employees/", "employees"),
        "attendance": ("attendance/", "attendance"),
        "leaves": ("leaves/", "leaves"),
        "payroll": ("payroll/", "payroll"),
        "compliance": ("compliance/", "documents"),
    }

    result = {}

    for name, (endpoint, key) in endpoints.items():
        try:
            response = api_request("GET", endpoint)
            result[name] = (
                response.get(key, [])
                if key
                else response
            )
        except Exception as error:
            result[name] = []
            st.warning(f"{name.title()} could not be loaded: {error}")

    return result


# ============================================================
# 4. AUTHENTICATION
# ============================================================

def clear_auth_query_params():
    """Remove one-time authentication parameters from the browser URL."""
    try:
        st.query_params.clear()
    except Exception:
        pass


def auth_action_screen():
    """
    Handle email-verification and password-reset links returned by Django.
    Returns True when an authentication action is being displayed.
    """
    try:
        action = st.query_params.get("auth_action", "")
        uid = st.query_params.get("uid", "")
        token = st.query_params.get("token", "")
    except Exception:
        return False

    if not action:
        return False

    st.markdown(
        """
        <div style="text-align:center;padding:30px 0 12px 0">
            <h1>🛡️ WorkGuard AI</h1>
            <p style="color:gray">Secure account verification</p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    if not uid or not token:
        st.error("This authentication link is incomplete.")
        if st.button("Back to login", use_container_width=True):
            clear_auth_query_params()
            st.rerun()
        return True

    if action == "verify":
        st.subheader("Verify your email")

        if st.session_state.get("verification_result") != token:
            try:
                result = api_request(
                    "POST",
                    "auth/verify-email/",
                    {"uid": uid, "token": token},
                )
                st.session_state.verification_result = token
                st.success(
                    result.get(
                        "message",
                        "Your email has been verified successfully.",
                    )
                )
                clear_auth_query_params()
            except Exception as error:
                st.error(str(error))
                clear_auth_query_params()
        else:
            st.success("Your email has already been verified.")

        st.info("You can now return to the login page.")
        if st.button("Continue to login", use_container_width=True):
            st.rerun()
        return True

    if action == "reset":
        st.subheader("Create a new password")
        st.write("Enter your new password below.")

        with st.form("password_reset_confirm_form"):
            new_password = st.text_input(
                "New password",
                type="password",
            )
            confirm_password = st.text_input(
                "Confirm new password",
                type="password",
            )
            reset_confirm = st.form_submit_button(
                "Update password",
                use_container_width=True,
            )

        if reset_confirm:
            if not new_password:
                st.error("Enter a new password.")
            elif new_password != confirm_password:
                st.error("Passwords do not match.")
            else:
                try:
                    result = api_request(
                        "POST",
                        "auth/password-reset-confirm/",
                        {
                            "uid": uid,
                            "token": token,
                            "password": new_password,
                        },
                    )
                    st.success(
                        result.get(
                            "message",
                            "Your password has been changed successfully.",
                        )
                    )
                    clear_auth_query_params()
                    st.info("You can now log in using your new password.")
                except Exception as error:
                    show_error(error)

        return True

    st.error("This authentication link is not recognised.")
    if st.button("Back to login", use_container_width=True):
        clear_auth_query_params()
        st.rerun()
    return True


def authentication_screen():
    st.markdown(
        """
        <div style="text-align:center;padding:30px 0 12px 0">
            <h1>🛡️ WorkGuard AI</h1>
            <p style="color:gray">
                Workforce Management Platform
            </p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    login_tab, register_tab, reset_tab = st.tabs(
        ["Log in", "Create account", "Forgot password"]
    )

    with login_tab:
        with st.form("login_form"):
            email = st.text_input("Email address")
            password = st.text_input("Password", type="password")
            submitted = st.form_submit_button(
                "Log in",
                use_container_width=True,
            )

        if submitted:
            try:
                result = api_request(
                    "POST",
                    "auth/login/",
                    {
                        "email": email.strip(),
                        "password": password,
                    },
                )

                st.session_state.token = result["token"]
                st.session_state.user = result.get("user", {})
                st.rerun()

            except Exception as error:
                show_error(error)

    with register_tab:
        with st.form("register_form"):
            new_email = st.text_input("Email address", key="reg_email")
            new_password = st.text_input(
                "Password",
                type="password",
                key="reg_password",
            )
            confirm_password = st.text_input(
                "Confirm password",
                type="password",
            )

            register = st.form_submit_button(
                "Create account",
                use_container_width=True,
            )

        if register:
            if new_password != confirm_password:
                st.error("Passwords do not match.")
            else:
                try:
                    result = api_request(
                        "POST",
                        "auth/register/",
                        {
                            "email": new_email.strip(),
                            "password": new_password,
                        },
                    )
                    st.success(
                        result.get(
                            "message",
                            "Account created. Verify your email before logging in.",
                        )
                    )
                    st.info(
                        "Open the email verification link sent by Django. "
                        "Then return here and log in."
                    )
                except Exception as error:
                    show_error(error)

    with reset_tab:
        with st.form("reset_form"):
            reset_email = st.text_input("Registered email address")
            reset_submit = st.form_submit_button(
                "Send password reset link",
                use_container_width=True,
            )

        if reset_submit:
            try:
                result = api_request(
                    "POST",
                    "auth/password-reset/",
                    {"email": reset_email.strip()},
                )
                st.success(
                    result.get(
                        "message",
                        "If the account exists, a reset link will be sent.",
                    )
                )
                st.info(
                    "If the account exists, check your inbox for the "
                    "password-reset link."
                )
            except Exception as error:
                show_error(error)

    st.caption(f"Django API: {API_BASE}")


if not st.session_state.token:
    if not auth_action_screen():
        authentication_screen()
    st.stop()


# ============================================================
# 5. SIDEBAR NAVIGATION
# ============================================================

PAGES = [
    "Dashboard",
    "HR Analytics",
    "Employees",
    "Attendance",
    "Leave Management",
    "Payroll",
    "Compliance",
    "Notification History",
    "Reports",
    "Record-Risk Detection",
    "AI Workforce Assistant",
    "Workflow Builder",
]

with st.sidebar:
    st.markdown(
        """
        <div style="display:flex;align-items:center;gap:12px;padding:.25rem 0 1rem;">
          <div style="width:42px;height:42px;border-radius:13px;background:#c8f169;
                      color:#17251f;display:grid;place-items:center;font-size:1.35rem;
                      font-weight:900;">W</div>
          <div>
            <div style="font-family:Manrope,sans-serif;font-size:1.12rem;
                        font-weight:800;color:#f4f8f2;letter-spacing:-.04em;">
              WorkGuard AI
            </div>
            <div style="font-size:.68rem;color:#9eafa2;letter-spacing:.09em;
                        text-transform:uppercase;">People operations</div>
          </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    user_email = st.session_state.user.get("email", "Signed in")
    st.caption(user_email)

    st.divider()

    selected_page = st.radio(
        "Navigation",
        PAGES,
        index=PAGES.index(st.session_state.page)
        if st.session_state.page in PAGES
        else 0,
    )

    st.session_state.page = selected_page

    st.divider()

    if st.button("🔄 Refresh data", use_container_width=True):
        st.rerun()

    if st.button("Log out", use_container_width=True):
        try:
            api_request("POST", "auth/logout/")
        except Exception:
            pass

        st.session_state.token = ""
        st.session_state.user = {}
        st.rerun()


page = st.session_state.page

st.markdown(
    f"""
    <div style="display:flex;align-items:center;justify-content:space-between;gap:1rem;
                flex-wrap:wrap;margin:0 0 1.7rem 0;">
      <div>
        <div style="font-size:.72rem;font-weight:800;letter-spacing:.13em;
                    text-transform:uppercase;color:#829087;margin-bottom:.45rem;">
          WORKFORCE OPERATIONS / {date.today().strftime("%A, %d %B %Y").upper()}
        </div>
        <div style="font-family:Manrope,sans-serif;font-size:2.35rem;font-weight:800;
                    letter-spacing:-.055em;line-height:1.15;color:#17251f;">
          {page}
        </div>
        <div style="font-size:.96rem;color:#718078;margin-top:.45rem;">
          A clearer view of your people, operations and compliance.
        </div>
      </div>
      <div style="display:inline-flex;align-items:center;gap:.55rem;background:#fff;
                  border:1px solid #e5e9e2;border-radius:999px;padding:.6rem .9rem;
                  color:#526357;font-size:.82rem;font-weight:700;">
        <span style="height:8px;width:8px;border-radius:50%;background:#9bc64c;"></span>
        Connected workspace
      </div>
    </div>
    """,
    unsafe_allow_html=True,
)


# ============================================================
# 6. DASHBOARD
# ============================================================

if page == "Dashboard":

    try:
        stats = get_data("dashboard/stats/")

        employees = stats.get("employees", {})
        attendance = stats.get("attendance", {})
        payroll = stats.get("payroll", {})
        compliance = stats.get("compliance", {})

        col1, col2, col3, col4 = st.columns(4)

        col1.metric(
            "Total Employees",
            employees.get("total", 0),
            f'{employees.get("active", 0)} active',
        )

        col2.metric(
            "Present Today",
            attendance.get("present_today", 0),
            f'{attendance.get("absent_today", 0)} absent',
        )

        col3.metric(
            "Pending Payroll",
            payroll.get("pending", 0),
        )

        col4.metric(
            "Valid Documents",
            compliance.get("valid", 0),
        )

        st.divider()

        left, right = st.columns(2)

        with left:
            st.subheader("Attendance Overview")
            st.metric(
                "Present Today",
                attendance.get("present_today", 0),
            )
            st.metric(
                "Absent Today",
                attendance.get("absent_today", 0),
            )

        with right:
            st.subheader("Compliance Overview")
            st.metric("Valid", compliance.get("valid", 0))
            st.metric(
                "Expiring Soon",
                compliance.get("expiring_soon", 0),
            )
            st.metric("Expired", compliance.get("expired", 0))

        st.divider()
        st.subheader("Recent Employees")

        employees_data = get_data("employees/", "employees")
        dataframe(employees_data[:5])

    except Exception as error:
        show_error(error)


# ============================================================
# 7. HR ANALYTICS
# ============================================================

elif page == "HR Analytics":

    try:
        analytics = get_data("dashboard/analytics/")

        attendance_data = analytics.get("attendance_trends", [])
        payroll_data = analytics.get("payroll_trends", [])

        st.subheader("Six-Month Attendance Trends")

        if attendance_data:
            attendance_df = pd.DataFrame(attendance_data)

            st.plotly_chart(
                px.line(
                    attendance_df,
                    x="month",
                    y=["present", "absent"],
                    markers=True,
                    title="Present and Absent Records",
                ),
                use_container_width=True,
            )

            st.dataframe(
                attendance_df,
                use_container_width=True,
                hide_index=True,
            )
        else:
            st.info("No attendance analytics available.")

        st.divider()
        st.subheader("Six-Month Payroll Trends")

        if payroll_data:
            payroll_df = pd.DataFrame(payroll_data)

            st.plotly_chart(
                px.bar(
                    payroll_df,
                    x="month",
                    y=["paid_amount", "pending_amount"],
                    barmode="group",
                    title="Paid and Pending Payroll",
                ),
                use_container_width=True,
            )

            st.dataframe(
                payroll_df,
                use_container_width=True,
                hide_index=True,
            )
        else:
            st.info("No payroll analytics available.")

        if attendance_data or payroll_data:
            csv_data = pd.DataFrame(
                attendance_data
            ).to_csv(index=False).encode("utf-8")

            st.download_button(
                "Download Attendance Analytics CSV",
                csv_data,
                "workguard_attendance_analytics.csv",
                "text/csv",
            )

    except Exception as error:
        show_error(error)


# ============================================================
# 8. EMPLOYEE MANAGEMENT
# ============================================================

elif page == "Employees":

    try:
        employees = get_data("employees/", "employees")
        st.subheader("Employee Records")

        search = st.text_input(
            "Search by name, ID, department or email"
        )

        filtered = [
            employee for employee in employees
            if search.lower() in " ".join(
                str(value)
                for value in employee.values()
            ).lower()
        ]

        dataframe(filtered)

        st.divider()
        st.subheader("Add Employee")

        with st.form("employee_create_form"):
            c1, c2 = st.columns(2)

            employee_code = c1.text_input("Employee ID")
            full_name = c2.text_input("Full name")
            email = c1.text_input("Email")
            phone = c2.text_input("Phone")
            department = c1.text_input("Department")
            designation = c2.text_input("Designation")
            joining_date = c1.date_input("Joining date", value=date.today())
            monthly_salary = c2.number_input(
                "Monthly salary (₹)",
                min_value=0.0,
                step=1000.0,
            )
            status = c1.selectbox(
                "Status",
                ["Active", "Inactive"],
            )

            add_employee = st.form_submit_button(
                "Add Employee",
                use_container_width=True,
            )

        if add_employee:
            payload = {
                "employee_id": employee_code.strip(),
                "full_name": full_name.strip(),
                "email": email.strip(),
                "phone": phone.strip(),
                "department": department.strip(),
                "designation": designation.strip(),
                "joining_date": joining_date.isoformat(),
                "monthly_salary": monthly_salary,
                "status": status,
            }

            try:
                api_request(
                    "POST",
                    "employees/create/",
                    payload,
                )
                notify("Employee added successfully.")
                st.success("Employee added successfully.")
                st.rerun()
            except Exception as error:
                show_error(error)

        st.divider()
        st.subheader("Update Employee")

        if employees:
            employee_options = {
                f'{e["employee_id"]} - {e["full_name"]}': e
                for e in employees
            }

            selected_label = st.selectbox(
                "Select employee to update",
                list(employee_options.keys()),
            )

            selected_employee = employee_options[selected_label]

            with st.form("employee_update_form"):
                u1, u2 = st.columns(2)

                updated_name = u1.text_input(
                    "Full name",
                    value=selected_employee.get("full_name", ""),
                )
                updated_email = u2.text_input(
                    "Email",
                    value=selected_employee.get("email", ""),
                )
                updated_phone = u1.text_input(
                    "Phone",
                    value=selected_employee.get("phone", ""),
                )
                updated_department = u2.text_input(
                    "Department",
                    value=selected_employee.get("department", ""),
                )
                updated_designation = u1.text_input(
                    "Designation",
                    value=selected_employee.get("designation", ""),
                )
                updated_salary = u2.number_input(
                    "Monthly salary",
                    min_value=0.0,
                    value=float(selected_employee.get("monthly_salary") or 0),
                )
                updated_status = st.selectbox(
                    "Status",
                    ["Active", "Inactive"],
                    index=0 if selected_employee.get("status") == "Active" else 1,
                )

                update_employee = st.form_submit_button("Save changes")

            if update_employee:
                payload = {
                    "full_name": updated_name.strip(),
                    "email": updated_email.strip(),
                    "phone": updated_phone.strip(),
                    "department": updated_department.strip(),
                    "designation": updated_designation.strip(),
                    "monthly_salary": updated_salary,
                    "status": updated_status,
                }

                try:
                    api_request(
                        "PUT",
                        f'employees/update/{selected_employee["id"]}/',
                        payload,
                    )
                    notify("Employee updated successfully.")
                    st.success("Employee updated.")
                    st.rerun()
                except Exception as error:
                    show_error(error)

            with st.expander("Delete employee"):
                st.warning(
                    "Deleting an employee may affect related workforce records."
                )

                confirm_delete = st.checkbox(
                    "I understand and want to delete this employee.",
                    key="confirm_employee_delete",
                )

                if st.button(
                    "Delete selected employee",
                    disabled=not confirm_delete,
                ):
                    try:
                        api_request(
                            "DELETE",
                            f'employees/delete/{selected_employee["id"]}/',
                        )
                        notify("Employee deleted.", "warning")
                        st.success("Employee deleted.")
                        st.rerun()
                    except Exception as error:
                        show_error(error)

    except Exception as error:
        show_error(error)


# ============================================================
# 9. ATTENDANCE MANAGEMENT
# ============================================================

elif page == "Attendance":

    try:
        employees = get_data("employees/", "employees")
        records = get_data("attendance/", "attendance")

        st.subheader("Attendance Summary")

        present = sum(
            record.get("status") == "Present"
            for record in records
            if record.get("date") == date.today().isoformat()
        )

        absent = sum(
            record.get("status") == "Absent"
            for record in records
            if record.get("date") == date.today().isoformat()
        )

        c1, c2, c3 = st.columns(3)
        c1.metric("Present Today", present)
        c2.metric("Absent Today", absent)
        c3.metric("Total Records", len(records))

        st.subheader("Attendance Records")
        dataframe(records)

        st.divider()
        st.subheader("Mark Attendance")

        active_employees = [
            e for e in employees
            if e.get("status") == "Active"
        ]

        if not active_employees:
            st.info("No active employees are available.")
        else:
            employee_options = {
                f'{e["employee_id"]} - {e["full_name"]}': e
                for e in active_employees
            }

            with st.form("attendance_form"):
                employee_label = st.selectbox(
                    "Employee",
                    list(employee_options.keys()),
                )

                attendance_date = st.date_input(
                    "Date",
                    value=date.today(),
                )

                a1, a2 = st.columns(2)
                check_in = a1.time_input(
                    "Check-in time",
                    value=pd.Timestamp("09:00").time(),
                )
                check_out = a2.time_input(
                    "Check-out time",
                    value=pd.Timestamp("18:00").time(),
                )

                attendance_status = st.selectbox(
                    "Status",
                    ["Present", "Absent"],
                )

                remarks = st.text_input("Remarks")

                mark_attendance = st.form_submit_button(
                    "Save Attendance",
                    use_container_width=True,
                )

            if mark_attendance:
                employee = employee_options[employee_label]

                payload = {
                    "employee_id": employee["employee_id"],
                    "date": attendance_date.isoformat(),
                    "check_in": (
                        check_in.strftime("%H:%M")
                        if attendance_status == "Present"
                        else ""
                    ),
                    "check_out": (
                        check_out.strftime("%H:%M")
                        if attendance_status == "Present"
                        else ""
                    ),
                    "status": attendance_status,
                    "remarks": remarks,
                }

                try:
                    api_request(
                        "POST",
                        "attendance/create/",
                        payload,
                    )
                    notify("Attendance recorded.")
                    st.success("Attendance recorded successfully.")
                    st.rerun()
                except Exception as error:
                    show_error(error)

        st.divider()
        st.subheader("Delete Attendance Record")

        if records:
            record_options = {
                f'{r["employee_name"]} | {r["date"]} | {r["status"]}': r
                for r in records
            }

            selected_record_label = st.selectbox(
                "Select attendance record",
                list(record_options.keys()),
            )

            selected_record = record_options[selected_record_label]

            if st.button("Delete attendance record"):
                try:
                    api_request(
                        "POST",
                        f'attendance/delete/{selected_record["id"]}/',
                    )
                    notify("Attendance record deleted.", "warning")
                    st.success("Record deleted.")
                    st.rerun()
                except Exception as error:
                    show_error(error)

    except Exception as error:
        show_error(error)


# ============================================================
# 10. LEAVE MANAGEMENT
# ============================================================

elif page == "Leave Management":

    try:
        employees = get_data("employees/", "employees")
        leave_response = api_request("GET", "leaves/")
        leaves = leave_response.get("leaves", [])

        c1, c2, c3, c4 = st.columns(4)
        c1.metric("Total Requests", leave_response.get("total", len(leaves)))
        c2.metric("Pending", leave_response.get("pending", 0))
        c3.metric("Approved", leave_response.get("approved", 0))
        c4.metric("Rejected", leave_response.get("rejected", 0))

        st.subheader("Leave Requests")
        dataframe(leaves)

        st.divider()
        st.subheader("Create Leave Request")

        active_employees = [
            employee for employee in employees
            if employee.get("status") == "Active"
        ]

        if active_employees:
            employee_options = {
                f'{e["employee_id"]} - {e["full_name"]}': e
                for e in active_employees
            }

            with st.form("leave_create_form"):
                employee_label = st.selectbox(
                    "Employee",
                    list(employee_options.keys()),
                )
                leave_type = st.selectbox(
    "Leave type",
    ["Casual", "Sick", "Earned", "Unpaid", "Other"],
    format_func=lambda value: {
        "Casual": "Casual Leave",
        "Sick": "Sick Leave",
        "Earned": "Earned Leave",
        "Unpaid": "Unpaid Leave",
        "Other": "Other",
    }[value],
)

                l1, l2 = st.columns(2)
                start_date = l1.date_input("Start date", value=date.today())
                end_date = l2.date_input("End date", value=date.today())

                reason = st.text_area("Reason")

                create_leave = st.form_submit_button(
                    "Submit Leave Request",
                    use_container_width=True,
                )

            if create_leave:
                employee = employee_options[employee_label]

                try:
                    api_request(
                        "POST",
                        "leaves/create/",
                        {
                            # Leave API expects the database primary key.
                            "employee_id": employee["id"],
                            "leave_type": leave_type,
                            "start_date": start_date.isoformat(),
                            "end_date": end_date.isoformat(),
                            "reason": reason.strip(),
                        },
                    )
                    notify("Leave request submitted.")
                    st.success("Leave request submitted.")
                    st.rerun()
                except Exception as error:
                    show_error(error)
        else:
            st.info("No active employees are available.")

        st.divider()
        st.subheader("Review Pending Leave")

        pending_leaves = [
            leave for leave in leaves
            if leave.get("status") == "Pending"
        ]

        if pending_leaves:
            leave_options = {
                f'{item["employee_name"]} | {item["start_date"]} to {item["end_date"]}': item
                for item in pending_leaves
            }

            selected_leave_label = st.selectbox(
                "Select request",
                list(leave_options.keys()),
            )

            selected_leave = leave_options[selected_leave_label]
            manager_remarks = st.text_area("Manager remarks")

            review_col1, review_col2 = st.columns(2)

            if review_col1.button("Approve", use_container_width=True):
                try:
                    api_request(
                        "POST",
                        f'leaves/status/{selected_leave["id"]}/',
                        {
                            "status": "Approved",
                            "manager_remarks": manager_remarks,
                        },
                    )
                    notify("Leave request approved.")
                    st.success("Leave approved.")
                    st.rerun()
                except Exception as error:
                    show_error(error)

            if review_col2.button("Reject", use_container_width=True):
                try:
                    api_request(
                        "POST",
                        f'leaves/status/{selected_leave["id"]}/',
                        {
                            "status": "Rejected",
                            "manager_remarks": manager_remarks,
                        },
                    )
                    notify("Leave request rejected.", "warning")
                    st.success("Leave rejected.")
                    st.rerun()
                except Exception as error:
                    show_error(error)
        else:
            st.info("There are no pending leave requests.")

    except Exception as error:
        show_error(error)


# ============================================================
# 11. PAYROLL MANAGEMENT
# ============================================================

elif page == "Payroll":

    try:
        employees = get_data("employees/", "employees")
        payroll_records = get_data("payroll/", "payroll")

        pending_records = [
            record for record in payroll_records
            if record.get("status") == "Pending"
        ]

        paid_records = [
            record for record in payroll_records
            if record.get("status") == "Paid"
        ]

        total_pending = sum(
            float(record.get("net_salary", 0))
            for record in pending_records
        )

        total_paid = sum(
            float(record.get("net_salary", 0))
            for record in paid_records
        )

        c1, c2, c3 = st.columns(3)
        c1.metric("Total Payroll Records", len(payroll_records))
        c2.metric("Pending Amount", money(total_pending))
        c3.metric("Paid Amount", money(total_paid))

        st.subheader("Payroll Records")
        dataframe(payroll_records)

        st.divider()
        st.subheader("Create Payroll")

        if employees:
            employee_options = {
                f'{e["employee_id"]} - {e["full_name"]}': e
                for e in employees
            }

            with st.form("payroll_create_form"):
                employee_label = st.selectbox(
                    "Employee",
                    list(employee_options.keys()),
                )

                p1, p2 = st.columns(2)
                month = p1.selectbox("Month", list(range(1, 13)), index=date.today().month - 1)
                year = p2.number_input(
                    "Year",
                    min_value=2000,
                    max_value=2100,
                    value=date.today().year,
                )

                basic_salary = st.number_input(
                    "Basic salary (₹)",
                    min_value=0.0,
                    step=1000.0,
                )
                allowances = st.number_input(
                    "Allowances (₹)",
                    min_value=0.0,
                    step=500.0,
                )
                deductions = st.number_input(
                    "Deductions (₹)",
                    min_value=0.0,
                    step=500.0,
                )

                st.caption(
                    f"Estimated net salary: "
                    f"{money(basic_salary + allowances - deductions)}"
                )

                create_payroll = st.form_submit_button(
                    "Create Payroll",
                    use_container_width=True,
                )

            if create_payroll:
                employee = employee_options[employee_label]

                try:
                    api_request(
                        "POST",
                        "payroll/create/",
                        {
                            "employee_id": employee["employee_id"],
                            "month": month,
                            "year": int(year),
                            "basic_salary": basic_salary,
                            "allowances": allowances,
                            "deductions": deductions,
                        },
                    )
                    notify("Payroll created.")
                    st.success("Payroll created successfully.")
                    st.rerun()
                except Exception as error:
                    show_error(error)

        st.divider()
        st.subheader("Mark Payroll as Paid")

        if pending_records:
            payroll_options = {
                f'{r["employee_name"]} | {r["month"]}/{r["year"]} | {money(r["net_salary"])}': r
                for r in pending_records
            }

            selected_payroll_label = st.selectbox(
                "Select pending payroll",
                list(payroll_options.keys()),
            )

            selected_payroll = payroll_options[selected_payroll_label]

            if st.button("Mark as Paid"):
                try:
                    api_request(
                        "POST",
                        f'payroll/mark-paid/{selected_payroll["id"]}/',
                    )
                    notify("Payroll marked as paid.")
                    st.success("Payroll marked as paid.")
                    st.rerun()
                except Exception as error:
                    show_error(error)
        else:
            st.info("There are no pending payroll records.")

        st.divider()
        st.subheader("Salary Slip")

        if payroll_records:
            slip_options = {
                f'{r["employee_name"]} | {r["month"]}/{r["year"]}': r
                for r in payroll_records
            }

            slip_label = st.selectbox(
                "Choose payroll record",
                list(slip_options.keys()),
            )

            slip_record = slip_options[slip_label]

            if st.button("Generate Salary Slip"):
                try:
                    response = api_request(
                        "GET",
                        f'payroll/salary-slip/{slip_record["id"]}/',
                    )

                    st.download_button(
                        "Download Salary Slip PDF",
                        response.content,
                        file_name=(
                            f'salary_slip_{slip_record["employee_id"]}_'
                            f'{slip_record["month"]}_{slip_record["year"]}.pdf'
                        ),
                        mime="application/pdf",
                    )
                except Exception as error:
                    show_error(error)

    except Exception as error:
        show_error(error)


# ============================================================
# 12. COMPLIANCE MANAGEMENT
# ============================================================

elif page == "Compliance":

    try:
        employees = get_data("employees/", "employees")
        documents = get_data("compliance/", "documents")

        st.subheader("Compliance Documents")
        dataframe(documents)

        st.divider()
        st.subheader("Upload Compliance Document")

        employee_options = {
            f'{e["employee_id"]} - {e["full_name"]}': e
            for e in employees
        }

        if employee_options:
            with st.form("compliance_upload_form"):
                employee_label = st.selectbox(
                    "Employee",
                    list(employee_options.keys()),
                )

                document_type = st.selectbox(
                    "Document type",
                    [
                        "Employment Agreement",
                        "Identity Proof",
                        "Tax Document",
                        "Labour Certificate",
                        "Other",
                    ],
                )

                document_name = st.text_input("Document name")
                issue_date = st.date_input(
                    "Issue date",
                    value=date.today(),
                )
                has_expiry = st.checkbox("Document has an expiry date")
                expiry_date = None

                if has_expiry:
                    expiry_date = st.date_input(
                        "Expiry date",
                        value=date.today(),
                    )

                notes = st.text_area("Notes")
                uploaded_file = st.file_uploader(
                    "Choose document",
                    type=["pdf", "png", "jpg", "jpeg", "doc", "docx"],
                )

                upload_document = st.form_submit_button(
                    "Upload Document",
                    use_container_width=True,
                )

            if upload_document:
                employee = employee_options[employee_label]

                if not document_name.strip():
                    st.error("Enter a document name.")
                else:
                    form_data = {
                        "employee_id": employee["employee_id"],
                        "document_type": document_type,
                        "document_name": document_name.strip(),
                        "issue_date": issue_date.isoformat(),
                        "expiry_date": (
                            expiry_date.isoformat()
                            if expiry_date
                            else ""
                        ),
                        "notes": notes,
                    }

                    file_data = None

                    if uploaded_file:
                        file_data = {
                            "document_file": (
                                uploaded_file.name,
                                uploaded_file.getvalue(),
                                uploaded_file.type,
                            )
                        }

                    try:
                        api_request(
                            "POST",
                            "compliance/create/",
                            data=form_data,
                            files=file_data,
                        )
                        notify("Compliance document uploaded.")
                        st.success("Document uploaded successfully.")
                        st.rerun()
                    except Exception as error:
                        show_error(error)

        st.divider()
        st.subheader("Delete Compliance Document")

        if documents:
            document_options = {
                f'{d["employee_name"]} | {d["document_name"]}': d
                for d in documents
            }

            selected_document_label = st.selectbox(
                "Select document",
                list(document_options.keys()),
            )

            selected_document = document_options[selected_document_label]

            if st.button("Delete selected document"):
                try:
                    api_request(
                        "DELETE",
                        f'compliance/delete/{selected_document["id"]}/',
                    )
                    notify("Compliance document deleted.", "warning")
                    st.success("Document deleted.")
                    st.rerun()
                except Exception as error:
                    show_error(error)

    except Exception as error:
        show_error(error)


# ============================================================
# 13. NOTIFICATION HISTORY
# ============================================================

elif page == "Notification History":

    st.subheader("In-App Notification History")

    st.caption(
        "This history is stored in the current Streamlit session. "
        "It is not a persistent Django notification database."
    )

    if st.button("Clear notification history"):
        st.session_state.notifications = []
        st.rerun()

    notifications = st.session_state.notifications

    if notifications:
        for item in notifications:
            if item["kind"] == "warning":
                st.warning(f'{item["time"]} — {item["message"]}')
            else:
                st.success(f'{item["time"]} — {item["message"]}')
    else:
        st.info(
            "No notifications in this session yet. "
            "Actions such as creating an employee or payroll record "
            "will appear here."
        )


# ============================================================
# 14. REPORTS
# ============================================================

elif page == "Reports":

    st.subheader("Workforce Reports")

    report_options = {
        "Employees": "employees",
        "Attendance": "attendance",
        "Leave Requests": "leaves",
        "Payroll": "payroll",
        "Compliance": "compliance",
        "Complete Workforce Report": "workforce",
    }

    selected_report = st.selectbox(
        "Select report",
        list(report_options.keys()),
    )

    selected_format = st.selectbox(
        "File format",
        ["Excel", "PDF"],
    )

    if selected_report == "Complete Workforce Report":
        st.info("The combined workforce report is available in Excel format.")
        selected_format = "Excel"

    if st.button("Generate Report", use_container_width=True):
        report_type = report_options[selected_report]
        file_format = selected_format.lower()

        try:
            response = api_request(
                "GET",
                f"reports/{report_type}/{file_format}/",
            )

            extension = "xlsx" if file_format == "excel" else "pdf"

            st.download_button(
                "Download Report",
                response.content,
                file_name=f"workguard_{report_type}_report.{extension}",
                mime=(
                    "application/vnd.openxmlformats-officedocument."
                    "spreadsheetml.sheet"
                    if extension == "xlsx"
                    else "application/pdf"
                ),
                use_container_width=True,
            )

        except Exception as error:
            show_error(error)


# ============================================================
# 15. RECORD-RISK DETECTION
# ============================================================

elif page == "Record-Risk Detection":

    st.subheader("Workforce Record-Risk Detection")

    st.caption(
        "Findings identify records that may need human review. "
        "They are not legal conclusions."
    )

    if st.button("Run Risk Detection", use_container_width=True):
        try:
            result = api_request(
                "GET",
                "reports/risk-detection/",
            )

            st.session_state["risk_results"] = result
            notify("Risk detection completed.")
        except Exception as error:
            show_error(error)

    risk_result = st.session_state.get("risk_results")

    if risk_result is not None:
        risks = (
            risk_result.get("risks", [])
            if isinstance(risk_result, dict)
            else []
        )

        if risks:
            high = sum(
                item.get("severity") == "High"
                for item in risks
            )
            medium = sum(
                item.get("severity") == "Medium"
                for item in risks
            )
            low = sum(
                item.get("severity") == "Low"
                for item in risks
            )

            c1, c2, c3, c4 = st.columns(4)
            c1.metric("Total Findings", len(risks))
            c2.metric("High", high)
            c3.metric("Medium", medium)
            c4.metric("Low", low)

            st.divider()

            severity_filter = st.multiselect(
                "Filter severity",
                ["High", "Medium", "Low"],
                default=["High", "Medium", "Low"],
            )

            filtered_risks = [
                risk for risk in risks
                if risk.get("severity") in severity_filter
            ]

            for risk in filtered_risks:
                with st.expander(
                    f'{risk.get("severity", "Unknown")} — '
                    f'{risk.get("title", "Risk finding")} — '
                    f'{risk.get("employee_name", "")}'
                ):
                    st.write(risk.get("description", ""))
                    st.write(
                        "**Recommendation:** "
                        + risk.get("recommendation", "")
                    )
                    st.caption(
                        f'Category: {risk.get("category", "-")} | '
                        f'Employee ID: {risk.get("employee_id", "-")}'
                    )

            st.download_button(
                "Download Risk Findings CSV",
                pd.DataFrame(risks).to_csv(index=False).encode("utf-8"),
                "workguard_risk_findings.csv",
                "text/csv",
            )
        else:
            st.success(
                "No risk findings were returned by the backend."
            )


# ============================================================
# 16. AI WORKFORCE ASSISTANT
# ============================================================

elif page == "AI Workforce Assistant":

    st.subheader("Ask WorkGuard AI")

    st.caption(
        "Ask questions about workforce records, attendance, payroll, "
        "employees, and compliance information."
    )

    example_questions = [
        "Give me a workforce overview.",
        "Which employees are absent today?",
        "Show pending payroll details.",
        "Which compliance documents are expiring soon?",
    ]

    st.write("Suggested questions")

    for question in example_questions:
        if st.button(question, key=f"question_{question}"):
            st.session_state["assistant_question"] = question

    with st.form("assistant_form"):
        question = st.text_area(
            "Your question",
            value=st.session_state.get("assistant_question", ""),
            max_chars=500,
            placeholder="Ask a question about your workforce...",
        )

        ask = st.form_submit_button(
            "Ask Assistant",
            use_container_width=True,
        )

    if ask:
        if not question.strip():
            st.warning("Enter a question first.")
        else:
            try:
                result = api_request(
                    "POST",
                    "dashboard/assistant/ask/",
                    {"question": question.strip()},
                )

                answer = result.get(
                    "answer",
                    "The assistant did not return an answer.",
                )

                st.markdown("### Assistant Response")
                st.write(answer)

            except Exception as error:
                show_error(error)


# ============================================================
# 17. WORKFLOW BUILDER
# ============================================================


# ============================================================
# WORKFLOW BUILDER - VISUAL NODE-TO-NODE EDITOR
# ============================================================

elif page == "Workflow Builder":

    st.subheader("Visual Workflow Builder")
    st.caption(
        "Drag nodes, connect them using their handles, "
        "and execute your workflow."
    )

    # --------------------------------------------------------
    # AVAILABLE NODE TYPES
    # --------------------------------------------------------

    NODE_TYPES = {
        "Start": {
            "action": "start",
            "node_type": "input",
            "description": "Workflow starting point",
        },
        "End": {
            "action": "end",
            "node_type": "output",
            "description": "Workflow ending point",
        },
        "Get Employees": {
            "action": "employees",
            "node_type": "default",
            "description": "Retrieve employee records",
        },
        "Get Attendance": {
            "action": "attendance",
            "node_type": "default",
            "description": "Retrieve attendance records",
        },
        "Get Payroll": {
            "action": "payroll",
            "node_type": "default",
            "description": "Retrieve payroll records",
        },
        "Get Compliance": {
            "action": "compliance",
            "node_type": "default",
            "description": "Retrieve compliance records",
        },
        "Get HR Analytics": {
            "action": "analytics",
            "node_type": "default",
            "description": "Retrieve HR analytics",
        },
        "Risk Detection": {
            "action": "risk",
            "node_type": "default",
            "description": "Run workforce risk detection",
        },
        "Condition": {
            "action": "condition",
            "node_type": "default",
            "description": "Evaluate a workflow condition",
        },
        "Human Review": {
            "action": "review",
            "node_type": "default",
            "description": "Pause for human review",
        },
        "Generate Report": {
            "action": "report",
            "node_type": "default",
            "description": "Generate a workforce report",
        },
    }

    # --------------------------------------------------------
    # INITIAL WORKFLOW
    # --------------------------------------------------------

    if "visual_workflow_state" not in st.session_state:

        start_node = StreamlitFlowNode(
            "start",
            (100, 180),
            {"content": "▶ START", "action": "start"},
            "input",
            "right",
            "left",
            connectable=True,
            deletable=False,
        )

        end_node = StreamlitFlowNode(
            "end",
            (850, 180),
            {"content": "■ END", "action": "end"},
            "output",
            "right",
            "left",
            connectable=True,
            deletable=False,
        )

        st.session_state.visual_workflow_state = StreamlitFlowState(
            nodes=[start_node, end_node],
            edges=[],
        )

    if "workflow_execution_log" not in st.session_state:
        st.session_state.workflow_execution_log = []

    if "workflow_edge_labels" not in st.session_state:
        st.session_state.workflow_edge_labels = {}

    # --------------------------------------------------------
    # ADD NODE
    # --------------------------------------------------------

    st.markdown("### Add workflow node")

    add_col1, add_col2 = st.columns([3, 1])

    with add_col1:
        selected_node_type = st.selectbox(
            "Choose node",
            list(NODE_TYPES.keys()),
            key="visual_node_type",
        )

    with add_col2:
        st.write("")
        st.write("")
        add_node_clicked = st.button(
            "＋ Add Node",
            use_container_width=True,
        )

    if add_node_clicked:

        node_info = NODE_TYPES[selected_node_type]
        node_id = str(uuid.uuid4())[:8]

        existing_nodes = (
            st.session_state.visual_workflow_state.nodes
        )

        position = (
            300 + (len(existing_nodes) % 4) * 220,
            100 + (len(existing_nodes) // 4) * 160,
        )

        new_node = StreamlitFlowNode(
            node_id,
            position,
            {
                "content": selected_node_type,
                "action": node_info["action"],
            },
            node_info["node_type"],
            "right",
            "left",
            connectable=True,
            deletable=True,
        )

        st.session_state.visual_workflow_state.nodes.append(
            new_node
        )

        st.rerun()

    # --------------------------------------------------------
    # VISUAL CANVAS
    # --------------------------------------------------------

    st.divider()
    st.markdown("### Workflow Canvas")

    st.info(
        "To connect nodes: drag from the small connection handle "
        "on one node to the handle on another node. "
        "Drag nodes to reposition them."
    )

    flow_state = streamlit_flow(
        key="workguard_visual_flow",
        state=st.session_state.visual_workflow_state,
        height=600,
        fit_view=True,
        show_controls=True,
        show_minimap=True,
        allow_new_edges=True,
        animate_new_edges=True,
        get_node_on_click=True,
        get_edge_on_click=True,
        enable_pane_menu=True,
        enable_node_menu=True,
        enable_edge_menu=True,
        pan_on_drag=True,
        allow_zoom=True,
        hide_watermark=False,
        layout=ManualLayout(),
    )

    if flow_state is not None:
        st.session_state.visual_workflow_state = flow_state

    # --------------------------------------------------------
    # NODE AND CONNECTION INFORMATION
    # --------------------------------------------------------

    current_state = st.session_state.visual_workflow_state
    nodes = current_state.nodes
    edges = current_state.edges

    st.divider()

    info1, info2, info3 = st.columns(3)

    info1.metric("Total Nodes", len(nodes))
    info2.metric("Connections", len(edges))
    info3.metric(
        "Workflow Status",
        "Ready" if len(edges) > 0 else "Not Connected",
    )

    # --------------------------------------------------------
    # NODE CONFIGURATION
    # --------------------------------------------------------

    st.markdown("### Node Configuration")

    configurable_nodes = [
        node for node in nodes
        if node.id not in ("start", "end")
    ]

    if configurable_nodes:

        node_options = {
            f'{node.data.get("content", node.id)} ({node.id})': node
            for node in configurable_nodes
        }

        selected_node_label = st.selectbox(
            "Select node",
            list(node_options.keys()),
            key="workflow_config_node",
        )

        selected_node = node_options[selected_node_label]

        st.write(
            "Node type:",
            selected_node.data.get("action", "unknown"),
        )

        if selected_node.data.get("action") == "condition":

            condition_field = st.selectbox(
                "Condition field",
                [
                    "total_employees",
                    "active_employees",
                    "pending_payroll",
                    "present_today",
                ],
            )

            condition_operator = st.selectbox(
                "Condition operator",
                [">", ">=", "<", "<=", "=="],
            )

            condition_value = st.number_input(
                "Compare against",
                value=0,
                step=1,
            )

            if st.button("Save Condition"):
                selected_node.data["condition"] = {
                    "field": condition_field,
                    "operator": condition_operator,
                    "value": condition_value,
                }
                st.success("Condition saved.")
                st.rerun()

        else:
            st.caption(
                NODE_TYPES.get(
                    selected_node.data.get("content"),
                    {},
                ).get("description", "Workflow action")
            )

        if st.button(
            "Delete Selected Node",
            type="secondary",
        ):

            current_state.nodes = [
                node for node in current_state.nodes
                if node.id != selected_node.id
            ]

            current_state.edges = [
                edge for edge in current_state.edges
                if edge.source != selected_node.id
                and edge.target != selected_node.id
            ]

            st.session_state.visual_workflow_state = current_state
            st.rerun()

    # --------------------------------------------------------
    # CONNECTION LABELS FOR CONDITIONAL BRANCHES
    # --------------------------------------------------------

    st.markdown("### Connection Labels")

    if edges:

        edge_options = {
            f'{edge.source} → {edge.target}': edge
            for edge in edges
        }

        selected_edge_label = st.selectbox(
            "Select connection",
            list(edge_options.keys()),
            key="workflow_edge_select",
        )

        selected_edge = edge_options[selected_edge_label]

        current_label = getattr(selected_edge, "label", "") or ""

        new_label = st.selectbox(
            "Connection condition",
            ["", "True", "False", "Next"],
            index=(
                ["", "True", "False", "Next"].index(current_label)
                if current_label in ["", "True", "False", "Next"]
                else 0
            ),
        )

        if st.button("Save Connection Label"):
            selected_edge.label = new_label
            st.session_state.visual_workflow_state = current_state
            st.rerun()

    else:
        st.caption("Create connections on the canvas first.")

    # --------------------------------------------------------
    # WORKFLOW EXECUTION HELPERS
    # --------------------------------------------------------

    def get_workflow_order(workflow_nodes, workflow_edges):

        node_map = {
            node.id: node
            for node in workflow_nodes
        }

        indegree = {
            node.id: 0
            for node in workflow_nodes
        }

        adjacency = {
            node.id: []
            for node in workflow_nodes
        }

        for edge in workflow_edges:

            if edge.source not in node_map or edge.target not in node_map:
                continue

            adjacency[edge.source].append(edge.target)
            indegree[edge.target] += 1

        queue = [
            node_id for node_id, degree in indegree.items()
            if degree == 0
        ]

        ordered = []

        while queue:

            current = queue.pop(0)
            ordered.append(node_map[current])

            for target in adjacency[current]:

                indegree[target] -= 1

                if indegree[target] == 0:
                    queue.append(target)

        if len(ordered) != len(workflow_nodes):
            raise ValueError(
                "The workflow contains a cycle. "
                "Remove circular connections before running it."
            )

        return ordered, adjacency

    def evaluate_workflow_condition(condition, stats):

        if not condition:
            return False

        field = condition.get("field")
        operator = condition.get("operator")
        expected = condition.get("value", 0)

        employees = stats.get("employees", {})
        attendance = stats.get("attendance", {})
        payroll = stats.get("payroll", {})

        actual_values = {
            "total_employees": employees.get("total", 0),
            "active_employees": employees.get("active", 0),
            "pending_payroll": payroll.get("pending", 0),
            "present_today": attendance.get("present_today", 0),
        }

        actual = actual_values.get(field, 0)

        operations = {
            ">": actual > expected,
            ">=": actual >= expected,
            "<": actual < expected,
            "<=": actual <= expected,
            "==": actual == expected,
        }

        return operations.get(operator, False)

    # --------------------------------------------------------
    # RUN WORKFLOW
    # --------------------------------------------------------

    st.divider()

    st.markdown("### Execute Workflow")

    if st.button(
        "▶ Run Workflow",
        type="primary",
        use_container_width=True,
    ):

        try:

            if not nodes:
                st.error("Add workflow nodes first.")

            elif not edges:
                st.error("Connect your workflow nodes first.")

            else:

                ordered_nodes, adjacency = get_workflow_order(
                    nodes,
                    edges,
                )

                node_map = {
                    node.id: node
                    for node in nodes
                }

                edge_map = {
                    (edge.source, edge.target): (
                        getattr(edge, "label", "") or ""
                    )
                    for edge in edges
                }

                start_nodes = [
                    node for node in ordered_nodes
                    if node.data.get("action") == "start"
                ]

                if len(start_nodes) != 1:
                    st.error(
                        "A workflow must contain exactly one Start node."
                    )
                    st.stop()

                stats = api_request(
                    "GET",
                    "dashboard/stats/",
                )

                results = {}
                execution_log = []
                current_id = start_nodes[0].id
                visited = set()

                progress = st.progress(0)
                status_area = st.empty()

                while current_id:

                    if current_id in visited:
                        raise ValueError(
                            "A circular workflow path was detected."
                        )

                    visited.add(current_id)

                    node = node_map[current_id]
                    action = node.data.get("action", "")
                    title = node.data.get("content", current_id)

                    status_area.info(f"Running: {title}")

                    result = None

                    if action == "start":
                        result = {"message": "Workflow started"}

                    elif action == "end":
                        result = {"message": "Workflow completed"}
                        execution_log.append(
                            {
                                "node": title,
                                "status": "Completed",
                            }
                        )
                        break

                    elif action == "employees":
                        result = api_request("GET", "employees/")

                    elif action == "attendance":
                        result = api_request("GET", "attendance/")

                    elif action == "payroll":
                        result = api_request("GET", "payroll/")

                    elif action == "compliance":
                        result = api_request("GET", "compliance/")

                    elif action == "analytics":
                        result = api_request("GET", "dashboard/analytics/")

                    elif action == "risk":
                        result = api_request(
                            "GET",
                            "reports/risk-detection/",
                        )

                    elif action == "condition":

                        condition = node.data.get("condition")

                        if not condition:
                            raise ValueError(
                                f"Configure the condition node: {title}"
                            )

                        condition_result = evaluate_workflow_condition(
                            condition,
                            stats,
                        )

                        result = {
                            "condition": condition,
                            "result": condition_result,
                        }

                    elif action == "review":
                        result = {
                            "message": (
                                "Human review step reached. "
                                "This version records the step but "
                                "does not pause for an external approval."
                            )
                        }

                    elif action == "report":
                        result = {
                            "message": (
                                "Report step reached. Use the Reports "
                                "section to download a report."
                            )
                        }

                    else:
                        raise ValueError(
                            f"Unsupported workflow action: {action}"
                        )

                    results[current_id] = result

                    execution_log.append(
                        {
                            "node": title,
                            "status": "Completed",
                            "result": str(result)[:500],
                        }
                    )

                    next_nodes = adjacency.get(current_id, [])

                    if action == "condition":

                        condition_result = result["result"]
                        wanted_label = (
                            "True" if condition_result else "False"
                        )

                        matching_targets = [
                            target
                            for target in next_nodes
                            if edge_map.get((current_id, target), "")
                            .lower() == wanted_label.lower()
                        ]

                        if not matching_targets:
                            raise ValueError(
                                f"Condition node '{title}' needs a "
                                f"connection labelled '{wanted_label}'."
                            )

                        current_id = matching_targets[0]

                    else:

                        if len(next_nodes) > 1:
                            raise ValueError(
                                f"Node '{title}' has multiple outgoing "
                                "connections. Use a Condition node to branch."
                            )

                        current_id = (
                            next_nodes[0]
                            if next_nodes
                            else None
                        )

                    progress.progress(
                        min(len(visited) / max(len(nodes), 1), 1.0)
                    )

                st.session_state.workflow_execution_log = execution_log
                st.session_state.workflow_last_results = results

                status_area.success("Workflow execution completed.")

        except Exception as error:
            st.session_state.workflow_execution_log = [
                {
                    "node": "Workflow",
                    "status": "Failed",
                    "result": str(error),
                }
            ]
            st.error(f"Workflow failed: {error}")

    # --------------------------------------------------------
    # EXECUTION HISTORY
    # --------------------------------------------------------

    if st.session_state.workflow_execution_log:

        st.divider()
        st.subheader("Execution Results")

        for item in st.session_state.workflow_execution_log:

            if item["status"] == "Completed":
                st.success(
                    f'{item["node"]}: Completed'
                )
            else:
                st.error(
                    f'{item["node"]}: {item.get("result", "Failed")}'
                )

        with st.expander("View execution details"):
            st.json(st.session_state.workflow_execution_log)

    # --------------------------------------------------------
    # RESET WORKFLOW
    # --------------------------------------------------------

    st.divider()

    if st.button("Reset Entire Workflow"):

        st.session_state.visual_workflow_state = StreamlitFlowState(
            nodes=[
                StreamlitFlowNode(
                    "start",
                    (100, 180),
                    {"content": "▶ START", "action": "start"},
                    "input",
                    "right",
                    "left",
                    connectable=True,
                    deletable=False,
                ),
                StreamlitFlowNode(
                    "end",
                    (850, 180),
                    {"content": "■ END", "action": "end"},
                    "output",
                    "right",
                    "left",
                    connectable=True,
                    deletable=False,
                ),
            ],
            edges=[],
        )

        st.session_state.workflow_execution_log = []
        st.session_state.workflow_last_results = {}

        st.rerun()

# ============================================================
# 18. FOOTER
# ============================================================

st.divider()

st.markdown(
    """
    <div style="display:flex;justify-content:space-between;gap:1rem;flex-wrap:wrap;
                border-top:1px solid #e5e9e2;padding-top:1rem;margin-top:2rem;
                color:#829087;font-size:.76rem;">
      <span><strong style="color:#526357;">WORKGUARD AI</strong> · People operations, made clearer.</span>
      <span>Secure workspace · Powered by Django</span>
    </div>
    """,
    unsafe_allow_html=True,
)
