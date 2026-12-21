import datetime
import pandas as pd
import streamlit as st
from supabase import create_client, Client

# ==========================================
# PAGE CONFIG & CUSTOM ECO-MODERN THEME
# ==========================================
st.set_page_config(
    page_title="BioLedger | Sustainable Asset DBMS",
    page_icon="🌿",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown(
    """
    <style>
    /* Main Hero Banner */
    .eco-hero {
        background: linear-gradient(135deg, #0D3B1E 0%, #1B5E20 55%, #2E7D32 100%);
        padding: 1.6rem 2rem;
        border-radius: 16px;
        color: #FFFFFF;
        margin-bottom: 1.5rem;
        box-shadow: 0 8px 24px rgba(27, 94, 32, 0.18);
        border: 1px solid rgba(255, 255, 255, 0.12);
    }
    .eco-hero h1 {
        color: #FFFFFF;
        margin: 0;
        font-size: 2rem;
        font-weight: 700;
        letter-spacing: -0.5px;
    }
    .eco-hero p {
        color: #C8E6C9;
        margin: 0.35rem 0 0 0;
        font-size: 1rem;
    }
    .eco-badge {
        display: inline-block;
        background: rgba(255, 255, 255, 0.16);
        color: #E8F5E9;
        padding: 0.2rem 0.7rem;
        border-radius: 999px;
        font-size: 0.78rem;
        font-weight: 600;
        margin-bottom: 0.5rem;
        letter-spacing: 0.4px;
    }

    /* Elevated KPI Cards */
    .kpi-card {
        background: #FFFFFF;
        padding: 1.15rem 1.25rem;
        border-radius: 14px;
        border-left: 5px solid #2E7D32;
        box-shadow: 0 4px 14px rgba(18, 43, 22, 0.06);
        margin-bottom: 0.8rem;
    }
    .kpi-label {
        font-size: 0.82rem;
        color: #4E6B52;
        font-weight: 600;
        text-transform: uppercase;
        letter-spacing: 0.5px;
    }
    .kpi-value {
        font-size: 1.75rem;
        font-weight: 700;
        color: #122B16;
        margin-top: 0.2rem;
    }
    .kpi-sub {
        font-size: 0.78rem;
        color: #2E7D32;
        margin-top: 0.15rem;
    }

    /* Login Card */
    .login-card {
        background: #FFFFFF;
        padding: 2rem;
        border-radius: 16px;
        box-shadow: 0 10px 30px rgba(18, 43, 22, 0.08);
        border: 1px solid #D8EAD9;
    }

    /* Tabs Polish */
    .stTabs [data-baseweb="tab-list"] {
        gap: 8px;
        background-color: #E6F2E8;
        padding: 6px;
        border-radius: 12px;
    }
    .stTabs [data-baseweb="tab"] {
        border-radius: 8px;
        padding: 8px 16px;
        font-weight: 600;
    }
    .stTabs [aria-selected="true"] {
        background-color: #FFFFFF !important;
        color: #1B5E20 !important;
        box-shadow: 0 2px 6px rgba(0, 0, 0, 0.06);
    }
    </style>
    """,
    unsafe_allow_html=True,
)

# ==========================================
# DATABASE CONFIG
# ==========================================
EVENTS_TABLE = "asset_lifecycle_events"
GREEN_SCORE_VIEW = "green_score_summary"
TIME_TRAVEL_RPC = "get_asset_state_at"
REFRESH_RPC = "refresh_green_score_view"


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
# HELPERS
# ==========================================
def fetch_green_scores() -> pd.DataFrame:
    try:
        res = supabase.table(GREEN_SCORE_VIEW).select("*").execute()
        return pd.DataFrame(res.data)
    except Exception as e:
        st.warning(f"Could not read `{GREEN_SCORE_VIEW}`: {e}")
        return pd.DataFrame()


def fetch_events(limit: int = 100) -> pd.DataFrame:
    try:
        res = (
            supabase.table(EVENTS_TABLE)
            .select("*")
            .order("id", desc=True)
            .limit(limit)
            .execute()
        )
        return pd.DataFrame(res.data)
    except Exception as e:
        st.warning(f"Could not read `{EVENTS_TABLE}`: {e}")
        return pd.DataFrame()


def refresh_materialized_view() -> bool:
    try:
        supabase.rpc(REFRESH_RPC).execute()
        return True
    except Exception:
        return False


def kpi_card(label: str, value: str, sub: str = ""):
    st.markdown(
        f"""
        <div class="kpi-card">
            <div class="kpi-label">{label}</div>
            <div class="kpi-value">{value}</div>
            <div class="kpi-sub">{sub}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


# ==========================================
# SESSION STATE (AUTH)
# ==========================================
if "logged_in" not in st.session_state:
    st.session_state.logged_in = False
    st.session_state.role = None
    st.session_state.username = ""

ADMIN_PASS = st.secrets.get("ADMIN_PASSWORD", "admin123")
USER_PASS = st.secrets.get("USER_PASSWORD", "student123")


def login_screen():
    st.markdown(
        """
        <div class="eco-hero">
            <div class="eco-badge">🌱 BITEMPORAL SUSTAINABILITY DBMS</div>
            <h1>🌿 BioLedger</h1>
            <p>Track campus asset lifecycles, carbon footprint, e-waste impact, and point-in-time audit trails.</p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    col1, col2, col3 = st.columns([1.2, 1.8, 1.2])
    with col2:
        st.markdown('<div class="login-card">', unsafe_allow_html=True)
        st.subheader("Sign In to BioLedger")
        role = st.selectbox("Select Role", ["User (Student)", "Admin"])
        name = st.text_input("Full Name", placeholder="e.g., Mohammadi Khanum")
        password = st.text_input("Password", type="password", placeholder="Enter role password")

        if st.button("Sign In →", use_container_width=True, type="primary"):
            if not name.strip():
                st.error("Please enter your full name.")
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
                st.error("Invalid password for the selected role.")
        st.markdown("</div>", unsafe_allow_html=True)


# ==========================================
# MAIN APPLICATION
# ==========================================
def main_app():
    # Sidebar
    with st.sidebar:
        st.markdown("## 🌿 BioLedger")
        st.caption("Sustainable Asset & E-Waste DBMS")
        st.divider()

        st.markdown(f"**👤 User:** {st.session_state.username}")
        role_badge = "🛡️ Admin" if st.session_state.role == "Admin" else "🎓 Student User"
        st.markdown(f"**Role:** {role_badge}")

        if supabase is None:
            st.error("🔴 Supabase not configured")
        else:
            st.success("🟢 Connected to Supabase")

        st.divider()
        st.markdown("**Quick Guide**")
        st.caption(
            "• **Overview:** Live KPIs, charts & filters\n"
            "• **Log Event:** Record lifecycle changes\n"
            "• **Asset Deep Dive:** Single-asset timeline\n"
            "• **Time-Travel:** Bitemporal state audit"
        )
        st.divider()

        if st.button("Logout", use_container_width=True):
            st.session_state.logged_in = False
            st.session_state.role = None
            st.session_state.username = ""
            st.rerun()

    # Hero Banner
    st.markdown(
        """
        <div class="eco-hero">
            <div class="eco-badge">♻️ LIVE SUSTAINABILITY LEDGER</div>
            <h1>🌿 BioLedger Dashboard</h1>
            <p>Real-time green-score analytics, lifecycle event tracking, and bitemporal time-travel auditing</p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    if supabase is None:
        st.warning(
            "Add `SUPABASE_URL` and `SUPABASE_KEY` in Streamlit Cloud **Settings → Secrets** to connect your database."
        )
        return

    tabs = [
        "📊 Overview & Analytics",
        "➕ Log Lifecycle Event",
        "🔍 Asset Deep Dive",
        "⏳ Time-Travel Audit",
    ]
    if st.session_state.role == "Admin":
        tabs.append("🛠️ Admin Controls")

    selected_tabs = st.tabs(tabs)

    # ------------------------------------------
    # TAB 1: OVERVIEW & ANALYTICS
    # ------------------------------------------
    with selected_tabs[0]:
        df_scores = fetch_green_scores()
        df_ev = fetch_events(limit=200)

        # KPI Row
        c1, c2, c3, c4 = st.columns(4)
        total_assets = len(df_scores) if not df_scores.empty else 0
        avg_green = f"{df_scores['green_score'].mean():.1f} / 100" if not df_scores.empty else "—"
        total_carbon = f"{df_scores['total_carbon_kg'].sum():.1f} kg" if not df_scores.empty else "0.0 kg"
        total_ewaste = f"{df_scores['total_ewaste_kg'].sum():.1f} kg" if not df_scores.empty else "0.0 kg"

        with c1:
            kpi_card("Tracked Assets", str(total_assets), "Active in BioLedger")
        with c2:
            kpi_card("Avg Green Score", avg_green, "Higher is greener")
        with c3:
            kpi_card("Total Carbon", total_carbon, "Cumulative CO₂e")
        with c4:
            kpi_card("Total E-Waste", total_ewaste, "Logged hardware waste")

        st.markdown("### 🌱 Green-Score Leaderboard & Charts")
        if not df_scores.empty:
            chart_col, table_col = st.columns([1.1, 1.4])
            with chart_col:
                st.caption("Green Score by Asset")
                chart_df = df_scores.set_index("asset_id")[["green_score"]]
                st.bar_chart(chart_df, color="#2E7D32")
            with table_col:
                st.caption("Materialized View: `green_score_summary`")
                st.dataframe(
                    df_scores,
                    use_container_width=True,
                    hide_index=True,
                    column_config={
                        "green_score": st.column_config.ProgressColumn(
                            "Green Score",
                            min_value=0,
                            max_value=100,
                            format="%.1f",
                        ),
                        "total_carbon_kg": st.column_config.NumberColumn("Carbon (kg)", format="%.1f"),
                        "total_ewaste_kg": st.column_config.NumberColumn("E-Waste (kg)", format="%.2f"),
                    },
                )
        else:
            st.info("No green-score records found yet. Log an event or load demo data in Admin Controls.")

        st.divider()
        st.markdown("### 📋 Recent Lifecycle Events")

        if not df_ev.empty:
            f1, f2, f3 = st.columns([1.5, 1, 1])
            with f1:
                search_q = st.text_input("Search by Asset ID, Name, or Notes", placeholder="Type to filter...")
            with f2:
                stages = ["All"] + sorted(df_ev["stage"].dropna().unique().tolist())
                stage_filter = st.selectbox("Filter by Stage", stages)
            with f3:
                recorders = ["All"] + sorted(df_ev["recorded_by"].dropna().unique().tolist())
                user_filter = st.selectbox("Filter by User", recorders)

            filtered = df_ev.copy()
            if search_q.strip():
                q = search_q.strip().lower()
                filtered = filtered[
                    filtered["asset_id"].astype(str).str.lower().str.contains(q)
                    | filtered["asset_name"].astype(str).str.lower().str.contains(q)
                    | filtered["notes"].astype(str).str.lower().str.contains(q)
                ]
            if stage_filter != "All":
                filtered = filtered[filtered["stage"] == stage_filter]
            if user_filter != "All":
                filtered = filtered[filtered["recorded_by"] == user_filter]

            st.dataframe(filtered, use_container_width=True, hide_index=True)

            # Stage distribution chart
            st.caption("Lifecycle Stage Distribution")
            stage_counts = df_ev["stage"].value_counts()
            st.bar_chart(stage_counts, color="#43A047")
        else:
            st.info("No lifecycle events recorded yet.")

    # ------------------------------------------
    # TAB 2: LOG LIFECYCLE EVENT
    # ------------------------------------------
    with selected_tabs[1]:
        st.subheader("Log New Asset Lifecycle Event")
        st.caption("Events are stored in `asset_lifecycle_events` and automatically refresh the Green-Score view.")

        with st.form("event_form", clear_on_submit=True):
            col1, col2 = st.columns(2)
            with col1:
                asset_id = st.text_input("Asset ID *", placeholder="e.g., LAB-PC-05")
                asset_name = st.text_input("Asset Name *", placeholder="e.g., Lenovo ThinkCentre M70")
                stage = st.selectbox(
                    "Lifecycle Stage",
                    ["procured", "in_use", "repaired", "recycled", "disposed"],
                )
            with col2:
                carbon_kg = st.number_input("Carbon Impact (kg CO₂e)", min_value=0.0, step=0.5, value=10.0)
                ewaste_kg = st.number_input("E-Waste Weight (kg)", min_value=0.0, step=0.1, value=0.0)
                valid_from = st.date_input("Valid From Date", value=datetime.date.today())

            notes = st.text_area("Audit Notes", placeholder="Details on installation, repair, or certified recycling...")
            submitted = st.form_submit_button("🌿 Save Lifecycle Event", type="primary", use_container_width=True)

            if submitted:
                if not asset_id.strip() or not asset_name.strip():
                    st.error("Both Asset ID and Asset Name are required.")
                else:
                    payload = {
                        "asset_id": asset_id.strip().upper(),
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
                        refresh_materialized_view()
                        st.success(f"Saved event for **{payload['asset_id']}** and updated Green-Score view!")
                    except Exception as e:
                        st.error(f"Insert failed: {e}")

    # ------------------------------------------
    # TAB 3: ASSET DEEP DIVE
    # ------------------------------------------
    with selected_tabs[2]:
        st.subheader("Asset Lifecycle Deep Dive")
        df_ev = fetch_events(limit=500)
        df_scores = fetch_green_scores()

        if not df_ev.empty:
            asset_ids = sorted(df_ev["asset_id"].dropna().unique().tolist())
            selected_asset = st.selectbox("Select an Asset ID to inspect", asset_ids)

            asset_history = df_ev[df_ev["asset_id"] == selected_asset].sort_values("recorded_at", ascending=True)
            score_row = df_scores[df_scores["asset_id"] == selected_asset] if not df_scores.empty else pd.DataFrame()

            if not score_row.empty:
                r = score_row.iloc[0]
                m1, m2, m3, m4 = st.columns(4)
                with m1:
                    kpi_card("Asset Name", str(r["asset_name"]), selected_asset)
                with m2:
                    kpi_card("Green Score", f"{r['green_score']:.1f} / 100", "Sustainability index")
                with m3:
                    kpi_card("Total Carbon", f"{r['total_carbon_kg']:.1f} kg", f"{r['total_events']} logged events")
                with m4:
                    kpi_card("Total E-Waste", f"{r['total_ewaste_kg']:.2f} kg", "Cumulative")

            st.markdown("#### Chronological Audit Trail")
            st.dataframe(asset_history, use_container_width=True, hide_index=True)
        else:
            st.info("No assets available to inspect yet.")

    # ------------------------------------------
    # TAB 4: TIME-TRAVEL AUDIT
    # ------------------------------------------
    with selected_tabs[3]:
        st.subheader("Bitemporal Time-Travel Audit")
        st.caption("Query the exact state of every campus asset at any historical date and time using PostgreSQL RPC.")

        col1, col2 = st.columns(2)
        with col1:
            query_date = st.date_input("As-Of Date", value=datetime.date.today())
        with col2:
            query_time = st.time_input("As-Of Time", value=datetime.time(23, 59))

        if st.button("⏳ Run Time-Travel Query", type="primary"):
            as_of_ts = datetime.datetime.combine(query_date, query_time).isoformat()
            try:
                res = supabase.rpc(TIME_TRAVEL_RPC, {"as_of_timestamp": as_of_ts}).execute()
                df_tt = pd.DataFrame(res.data)
                if not df_tt.empty:
                    st.success(f"Showing {len(df_tt)} asset state(s) as of `{as_of_ts}`")
                    st.dataframe(df_tt, use_container_width=True, hide_index=True)

                    csv_tt = df_tt.to_csv(index=False).encode("utf-8")
                    st.download_button(
                        "📥 Download Snapshot (CSV)",
                        data=csv_tt,
                        file_name=f"bioledger_snapshot_{query_date}.csv",
                        mime="text/csv",
                    )
                else:
                    st.info(f"No asset states existed as of `{as_of_ts}`.")
            except Exception as e:
                st.error(f"Time-travel RPC `{TIME_TRAVEL_RPC}` failed: {e}")

    # ------------------------------------------
    # TAB 5: ADMIN CONTROLS
    # ------------------------------------------
    if st.session_state.role == "Admin":
        with selected_tabs[4]:
            st.subheader("Admin Database Controls")

            col1, col2, col3 = st.columns(3)

            with col1:
                st.markdown("#### 🔄 Materialized View")
                if st.button("Refresh Green-Score View", type="primary", use_container_width=True):
                    if refresh_materialized_view():
                        st.success("Materialized view refreshed!")
                    else:
                        st.error("Failed to refresh view.")

            with col2:
                st.markdown("#### 📥 Export Audit Data")
                df_all = fetch_events(limit=1000)
                if not df_all.empty:
                    csv = df_all.to_csv(index=False).encode("utf-8")
                    st.download_button(
                        label="Download Full Audit Log (CSV)",
                        data=csv,
                        file_name="bioledger_full_audit.csv",
                        mime="text/csv",
                        use_container_width=True,
                    )
                else:
                    st.info("No records to export.")

            with col3:
                st.markdown("#### 🧪 Demo Data")
                if st.button("Insert Sample Campus Data", use_container_width=True):
                    demo_rows = [
                        {
                            "asset_id": "LAB-PC-01",
                            "asset_name": "Dell OptiPlex 7090",
                            "stage": "procured",
                            "carbon_kg": 45.0,
                            "ewaste_kg": 0.0,
                            "valid_from": "2026-01-10",
                            "recorded_by": st.session_state.username,
                            "notes": "Installed in CSE Lab 1",
                        },
                        {
                            "asset_id": "LAB-PC-01",
                            "asset_name": "Dell OptiPlex 7090",
                            "stage": "repaired",
                            "carbon_kg": 5.5,
                            "ewaste_kg": 0.2,
                            "valid_from": "2026-06-15",
                            "recorded_by": st.session_state.username,
                            "notes": "Replaced SSD and cooling fan",
                        },
                        {
                            "asset_id": "PROJ-04",
                            "asset_name": "Epson EcoTank Projector",
                            "stage": "in_use",
                            "carbon_kg": 18.0,
                            "ewaste_kg": 0.0,
                            "valid_from": "2026-02-01",
                            "recorded_by": st.session_state.username,
                            "notes": "Seminar Hall B",
                        },
                    ]
                    try:
                        supabase.table(EVENTS_TABLE).insert(demo_rows).execute()
                        refresh_materialized_view()
                        st.success("Demo data inserted and view refreshed!")
                        st.rerun()
                    except Exception as e:
                        st.error(f"Could not insert demo data: {e}")

            st.divider()
            st.markdown("#### 🗑️ Delete Lifecycle Event")
            df_del = fetch_events(limit=200)
            if not df_del.empty:
                st.dataframe(
                    df_del[["id", "asset_id", "asset_name", "stage", "recorded_by", "recorded_at"]],
                    use_container_width=True,
                    hide_index=True,
                )
                d1, d2 = st.columns([2, 1])
                with d1:
                    event_id = st.selectbox("Select Event ID to delete", df_del["id"].tolist())
                with d2:
                    st.write("")
                    st.write("")
                    if st.button("Delete Selected Event", type="secondary", use_container_width=True):
                        supabase.table(EVENTS_TABLE).delete().eq("id", event_id).execute()
                        refresh_materialized_view()
                        st.success(f"Deleted Event ID {event_id} and refreshed view.")
                        st.rerun()
            else:
                st.info("No lifecycle events available to delete.")


# ==========================================
# ENTRY POINT
# ==========================================
if st.session_state.logged_in:
    main_app()
else:
    login_screen()
    
