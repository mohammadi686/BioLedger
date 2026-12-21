import datetime
import pandas as pd
import streamlit as st
from supabase import create_client, Client

# ==========================================
# PAGE CONFIG & ECO STYLING
# ==========================================
st.set_page_config(
    page_title="BioLedger | Sustainable Asset DBMS",
    page_icon="🌿",
    layout="wide",
)

st.markdown(
    """
    <style>
    .eco-header {
        background: linear-gradient(90deg, #1B5E20, #43A047);
        padding: 1.2rem 1.5rem;
        border-radius: 12px;
        color: white;
        margin-bottom: 1.2rem;
    }
    .eco-header h1 { color: white; margin: 0; font-size: 1.8rem; }
    .eco-header p { color: #E8F5E9; margin: 0.25rem 0 0 0; }
    </style>
    """,
    unsafe_allow_html=True,
)

# ==========================================
# DATABASE CONFIG (Match your Supabase names)
# ==========================================
EVENTS_TABLE = "asset_lifecycle_events"
GREEN_SCORE_VIEW = "green_score_summary"
TIME_TRAVEL_RPC = "get_asset_state_at"

# ==========================================
# SUPABASE CONNECTION
# ==========================================
@st.cache_resource
def get_supabase() -> Client | None:
    try:
        url = st.secrets["SUPABASE_URL"]
        key = st.secrets["SUPABASE_KEY"]
        return create_client(url, key)
    except Exception:
        return None


supabase = get_supabase()

# ==========================================
# SESSION STATE (AUTH)
# ==========================================
if "logged_in" not in st.session_state:
    st.session_state.logged_in = False
    st.session_state.role = None
    st.session_state.username = ""

# Demo credentials (update or move to st.secrets if needed)
ADMIN_PASS = st.secrets.get("ADMIN_PASSWORD", "admin123")
USER_PASS = st.secrets.get("USER_PASSWORD", "student123")


def login_screen():
    st.markdown(
        """
        <div class="eco-header">
            <h1>🌿 BioLedger</h1>
            <p>Bitemporal Sustainable Asset & E-Waste Management System</p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    col1, col2, col3 = st.columns([1, 2, 1])
    with col2:
        st.subheader("Sign In")
        role = st.selectbox("Select Role", ["User (Student)", "Admin"])
        name = st.text_input("Full Name", placeholder="e.g., Mohammadi Khanum")
        password = st.text_input("Password", type="password")

        if st.button("Login", use_container_width=True, type="primary"):
            if not name.strip():
                st.error("Please enter your name.")
            elif role == "Admin" and password == ADMIN_PASS:
                st.session_state.logged_in = True
                st.session_state.role = "Admin"
                st.session_state.username = name.strip()
                st.rerun()
            elif role == "User (Student)" and password == USER_PASS:
                st.session_state.logged_in = True
                st.session_state.role = "User"
                st.session_state.username = name.strip()
                st.rerun()
            else:
                st.error("Invalid password.")


# ==========================================
# MAIN APP
# ==========================================
def main_app():
    # Sidebar
    with st.sidebar:
        st.markdown(f"### 🌿 BioLedger")
        st.write(f"**User:** {st.session_state.username}")
        st.write(f"**Role:** `{st.session_state.role}`")
        st.divider()

        if supabase is None:
            st.error("Supabase secrets not configured.")
        else:
            st.success("Connected to Supabase")

        if st.button("Logout", use_container_width=True):
            st.session_state.logged_in = False
            st.session_state.role = None
            st.session_state.username = ""
            st.rerun()

    st.markdown(
        """
        <div class="eco-header">
            <h1>🌿 BioLedger Dashboard</h1>
            <p>Track asset lifecycles, carbon footprint, green scores, and bitemporal audit history</p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    if supabase is None:
        st.warning(
            "Add `SUPABASE_URL` and `SUPABASE_KEY` in Streamlit Cloud **Settings → Secrets** to connect your database."
        )
        return

    tabs = ["📊 Green Score & Overview", "➕ Log Lifecycle Event", "⏳ Time-Travel Audit"]
    if st.session_state.role == "Admin":
        tabs.append("🛠️ Admin Controls")

    selected_tabs = st.tabs(tabs)

    # ------------------------------------------
    # TAB 1: GREEN SCORE & OVERVIEW
    # ------------------------------------------
    with selected_tabs[0]:
        st.subheader("Sustainability & Green-Score Metrics")
        try:
            res = supabase.table(GREEN_SCORE_VIEW).select("*").execute()
            df_scores = pd.DataFrame(res.data)
            if not df_scores.empty:
                st.dataframe(df_scores, use_container_width=True)
            else:
                st.info("No green-score records found yet.")
        except Exception as e:
            st.warning(f"Could not read `{GREEN_SCORE_VIEW}`: {e}")

        st.subheader("Recent Lifecycle Events")
        try:
            ev = supabase.table(EVENTS_TABLE).select("*").order("id", desc=True).limit(20).execute()
            df_ev = pd.DataFrame(ev.data)
            if not df_ev.empty:
                st.dataframe(df_ev, use_container_width=True)
            else:
                st.info("No lifecycle events recorded yet.")
        except Exception as e:
            st.warning(f"Could not read `{EVENTS_TABLE}`: {e}")

    # ------------------------------------------
    # TAB 2: LOG LIFECYCLE EVENT
    # ------------------------------------------
    with selected_tabs[1]:
        st.subheader("Log Asset Lifecycle Event")
        with st.form("event_form", clear_on_submit=True):
            col1, col2 = st.columns(2)
            with col1:
                asset_id = st.text_input("Asset ID", placeholder="e.g., LAB-PC-01")
                asset_name = st.text_input("Asset Name", placeholder="e.g., Dell OptiPlex 7090")
                stage = st.selectbox(
                    "Lifecycle Stage",
                    ["procured", "in_use", "repaired", "recycled", "disposed"],
                )
            with col2:
                carbon_kg = st.number_input("Carbon Impact (kg CO₂e)", min_value=0.0, step=0.5)
                ewaste_kg = st.number_input("E-Waste Weight (kg)", min_value=0.0, step=0.1)
                valid_from = st.date_input("Valid From Date", value=datetime.date.today())

            notes = st.text_area("Audit Notes", placeholder="Optional notes on maintenance or disposal...")
            submitted = st.form_submit_button("Save Event", type="primary")

            if submitted:
                if not asset_id.strip():
                    st.error("Asset ID is required.")
                else:
                    payload = {
                        "asset_id": asset_id.strip(),
                        "asset_name": asset_name.strip(),
                        "stage": stage,
                        "carbon_kg": carbon_kg,
                        "ewaste_kg": ewaste_kg,
                        "valid_from": valid_from.isoformat(),
                        "recorded_by": st.session_state.username,
                        "notes": notes.strip(),
                    }
                    try:
                        supabase.table(EVENTS_TABLE).insert(payload).execute()
                        st.success(f"Event logged for **{asset_id}**!")
                    except Exception as e:
                        st.error(f"Insert failed (check column names in Supabase): {e}")

    # ------------------------------------------
    # TAB 3: TIME-TRAVEL AUDIT
    # ------------------------------------------
    with selected_tabs[2]:
        st.subheader("Bitemporal Time-Travel Audit")
        col1, col2 = st.columns(2)
        with col1:
            query_date = st.date_input("As-Of Date", value=datetime.date.today())
        with col2:
            query_time = st.time_input("As-Of Time", value=datetime.time(23, 59))

        if st.button("Run Time-Travel Query", type="primary"):
            as_of_ts = datetime.datetime.combine(query_date, query_time).isoformat()
            try:
                res = supabase.rpc(TIME_TRAVEL_RPC, {"as_of_timestamp": as_of_ts}).execute()
                df_tt = pd.DataFrame(res.data)
                if not df_tt.empty:
                    st.success(f"Showing asset states as of `{as_of_ts}`")
                    st.dataframe(df_tt, use_container_width=True)
                else:
                    st.info(f"No asset states found as of `{as_of_ts}`.")
            except Exception as e:
                st.error(f"Time-travel RPC `{TIME_TRAVEL_RPC}` failed: {e}")

    # ------------------------------------------
    # TAB 4: ADMIN CONTROLS
    # ------------------------------------------
    if st.session_state.role == "Admin":
        with selected_tabs[3]:
            st.subheader("Admin Database Controls")
            if st.button("Refresh Materialized Green-Score View"):
                try:
                    supabase.rpc("refresh_green_score_view").execute()
                    st.success("Materialized view refreshed!")
                except Exception as e:
                    st.warning(f"RPC call failed: {e}")


# ==========================================
# ENTRY POINT
# ==========================================
if st.session_state.logged_in:
    main_app()
else:
    login_screen()
