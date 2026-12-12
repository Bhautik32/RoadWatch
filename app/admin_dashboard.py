import os
import re
import sqlite3
import urllib.parse
import pandas as pd
import streamlit as st

APP_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.dirname(APP_DIR)
DB_PATH = os.path.join(PROJECT_ROOT, "roadwatch_users_copy.db")


def init_reports_table():
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("""
        CREATE TABLE IF NOT EXISTS reports (
            ticket_id TEXT PRIMARY KEY,
            username TEXT,
            timestamp TEXT,
            location TEXT,
            latitude REAL,
            longitude REAL,
            severity TEXT,
            detections_summary TEXT,
            notes TEXT,
            conditions TEXT,
            status TEXT,
            annotated_image_path TEXT
        )
    """)
    conn.commit()
    conn.close()


def fetch_all_reports() -> pd.DataFrame:
    conn = sqlite3.connect(DB_PATH)
    df = pd.read_sql_query("SELECT * FROM reports ORDER BY timestamp DESC", conn)
    conn.close()
    return df


def update_ticket_status(ticket_id: str, new_status: str):
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("UPDATE reports SET status = ? WHERE ticket_id = ?", (new_status, ticket_id))
    conn.commit()
    conn.close()


def parse_damage_counts(df: pd.DataFrame) -> pd.DataFrame:
    totals = {
        "Potholes": 0,
        "Alligator Cracks": 0,
        "Transverse Cracks": 0,
        "Longitudinal Cracks": 0,
    }
    if df.empty or "detections_summary" not in df.columns:
        return pd.DataFrame({"Damage Type": list(totals.keys()), "Count": [0, 0, 0, 0]})

    patterns = {
        "Potholes": r"pothole\s*\((\d+)\)",
        "Alligator Cracks": r"alligator crack\s*\((\d+)\)",
        "Transverse Cracks": r"transverse crack\s*\((\d+)\)",
        "Longitudinal Cracks": r"longitudinal crack\s*\((\d+)\)",
    }

    for summary in df["detections_summary"].fillna(""):
        text = summary.lower()
        for label, pat in patterns.items():
            matches = re.findall(pat, text)
            if matches:
                totals[label] += sum(int(m) for m in matches)
            elif label.split()[0].lower() in text:
                totals[label] += 1

    return pd.DataFrame({"Damage Type": list(totals.keys()), "Count": list(totals.values())})

def _render_admin_ui(username=None, email=None):
    init_reports_table()
    df = fetch_all_reports()

    # Top Header Bar
    head_l, head_csv, head_out = st.columns([3.6, 1.1, 0.8], vertical_alignment="center")
    with head_l:
        st.markdown("### 🛡️ **RoadWatch Admin Portal** &nbsp;|&nbsp; <span style='font-size:0.95rem; color:#64748B; font-weight:400;'>Query Analytics & Triage</span>", unsafe_allow_html=True)
    with head_csv:
        csv_bytes = df.to_csv(index=False).encode("utf-8")
        st.download_button(
            "📥 Download CSV",
            data=csv_bytes,
            file_name="roadwatch_queries.csv",
            mime="text/csv",
            width="stretch"
        )
    with head_out:
        if st.button("Logout", width="stretch"):
            for key in list(st.session_state.keys()):
                del st.session_state[key]
            st.rerun()

    st.divider()

    # 1. Top KPI Summary Row
    total_q = len(df)
    pending_q = len(df[df["status"].isin(["Submitted", "AI Verified"])]) if not df.empty else 0
    assigned_q = len(df[df["status"] == "Assigned to Dept"]) if not df.empty else 0
    resolved_q = len(df[df["status"] == "Fixed"]) if not df.empty else 0

    k1, k2, k3, k4 = st.columns(4)
    with k1:
        with st.container(border=True):
            st.caption("Total Citizen Queries")
            st.markdown(f"## {total_q}")
    with k2:
        with st.container(border=True):
            st.caption("🟡 Pending Review")
            st.markdown(f"## {pending_q}")
    with k3:
        with st.container(border=True):
            st.caption("🔵 Assigned to Dept")
            st.markdown(f"## {assigned_q}")
    with k4:
        with st.container(border=True):
            st.caption("🟢 Resolved (Fixed)")
            st.markdown(f"## {resolved_q}")

    # 2. Lightweight Analytics Section (Map-Free)
    chart_l, chart_r = st.columns(2, gap="large")

    with chart_l:
        with st.container(border=True):
            st.markdown("**AI Damage Type Analysis**")
            damage_df = parse_damage_counts(df)
            st.bar_chart(damage_df.set_index("Damage Type"), height=220, color="#2563EB")

    with chart_r:
        with st.container(border=True):
            st.markdown("**Pending vs. Resolved by Priority**")
            if not df.empty:
                temp = df.copy()
                temp["State"] = temp["status"].apply(lambda s: "Resolved" if s == "Fixed" else "Pending / Active")
                pivot = temp.groupby(["severity", "State"]).size().unstack(fill_value=0)
                st.bar_chart(pivot, height=220)
            else:
                st.info("No citizen queries submitted yet. Submit a report from the Citizen Dashboard to view analytics.")

# 3. Citizen Query Queue + Quick Action Inspector
    q_col, act_col = st.columns([1.65, 1], gap="large")

    with q_col:
        st.markdown("#### Citizen Query Queue")
        f_col1, f_col2 = st.columns([1.5, 1], vertical_alignment="center")
        with f_col1:
            status_filter = st.radio(
                "Status Filter",
                ["All", "Pending", "Assigned", "Resolved"],
                horizontal=True,
                label_visibility="collapsed"
            )
        with f_col2:
            search_query = st.text_input(
                "Search",
                placeholder="🔍 Search Ticket ID or Location...",
                label_visibility="collapsed"
            )

        filtered_df = df.copy()
        if not filtered_df.empty:
            if status_filter == "Pending":
                filtered_df = filtered_df[filtered_df["status"].isin(["Submitted", "AI Verified"])]
            elif status_filter == "Assigned":
                filtered_df = filtered_df[filtered_df["status"] == "Assigned to Dept"]
            elif status_filter == "Resolved":
                filtered_df = filtered_df[filtered_df["status"] == "Fixed"]

            if search_query.strip():
                q_str = search_query.strip().lower()
                filtered_df = filtered_df[
                    filtered_df["ticket_id"].str.lower().str.contains(q_str, na=False) |
                    filtered_df["location"].str.lower().str.contains(q_str, na=False) |
                    filtered_df["username"].str.lower().str.contains(q_str, na=False)
                ]

            display_cols = ["ticket_id", "location", "detections_summary", "severity", "status", "username", "timestamp"]
            st.dataframe(
                filtered_df[display_cols],
                width="stretch",
                hide_index=True,
                height=340,
                column_config={
                    "ticket_id": "Ticket ID",
                    "location": "Location",
                    "detections_summary": "AI Detections",
                    "severity": "Priority",
                    "status": "Status",
                    "username": "Citizen",
                    "timestamp": "Submitted At"
                }
            )
        else:
            st.info("No reports in the database yet.")
            
    with act_col:
        st.markdown("#### Ticket Quick Action")
        with st.container(border=True):
            if not df.empty:
                ticket_options = df["ticket_id"].tolist()
                selected_ticket = st.selectbox("Select Ticket ID", ticket_options)
                row = df[df["ticket_id"] == selected_ticket].iloc[0]

                img_path = row["annotated_image_path"]
                if img_path and os.path.exists(img_path):
                    st.image(img_path, width="stretch")
                else:
                    st.caption("Annotated image preview unavailable.")

                st.markdown(f"**Location:** {row['location']}")
                params = urllib.parse.urlencode({"api": "1", "query": str(row["location"])})
                gmaps_url = "https://google.com?" + params
                st.markdown(
                    f'<a href="{gmaps_url}" target="_blank" style="display:block; text-align:center; padding:0.45rem 0.75rem; background-color:#262730; color:#fafafa; border:1px solid rgba(250,250,250,0.2); border-radius:0.5rem; text-decoration:none; font-weight:500; margin-bottom:0.75rem;">🗺️ View Location on Google Maps</a>',
                    unsafe_allow_html=True,
                )

                st.markdown(f"**AI Detections:** {row['detections_summary']}")
                if row["conditions"]:
                    st.markdown(f"**Road Conditions:** `{row['conditions']}`")
                if row["notes"]:
                    st.caption(f"**Citizen Notes:** {row['notes']}")

                status_choices = ["AI Verified", "Assigned to Dept", "Fixed"]
                curr_idx = status_choices.index(row["status"]) if row["status"] in status_choices else 0
                new_status = st.selectbox("Update Ticket Status", status_choices, index=curr_idx)

                if st.button("Update Status", type="primary", width="stretch"):
                    update_ticket_status(selected_ticket, new_status)
                    st.success(f"Ticket **{selected_ticket}** updated to **{new_status}**!")
                    st.rerun()
            else:
                st.caption("Select a citizen ticket here to inspect its AI image and update its repair status.")


def show_admin_dashboard(*args, **kwargs):
    if args or kwargs:
        _render_admin_ui(*args, **kwargs)
        return lambda *a, **kw: None
    _render_admin_ui()
    return lambda *a, **kw: None


def admin_dashboard(*args, **kwargs):
    return show_admin_dashboard(*args, **kwargs)


if __name__ == "__main__":
    st.set_page_config(page_title="RoadWatch Admin Portal", layout="wide")
    _render_admin_ui()
