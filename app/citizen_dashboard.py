import os
import sys
import re
import glob
import uuid
import hashlib
import sqlite3
import subprocess
from datetime import datetime
from PIL import Image
import streamlit as st

APP_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.dirname(APP_DIR)
DB_PATH = os.path.join(PROJECT_ROOT, "roadwatch_users_copy.db")
PREDICT_SCRIPT = os.path.join(APP_DIR, "predict.py")
PREDICTIONS_DIR = os.path.join(PROJECT_ROOT, "predictions")
TEMP_UPLOAD_DIR = os.path.join(PROJECT_ROOT, "temp_uploads")

os.makedirs(PREDICTIONS_DIR, exist_ok=True)
os.makedirs(TEMP_UPLOAD_DIR, exist_ok=True)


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


def save_citizen_report(data: dict):
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("""
        INSERT INTO reports VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        data["ticket_id"],
        data["username"],
        data["timestamp"],
        data["location"],
        data["latitude"],
        data["longitude"],
        data["severity"],
        data["detections_summary"],
        data["notes"],
        data["conditions"],
        data["status"],
        data["annotated_image_path"]
    ))
    conn.commit()
    conn.close()


def get_citizen_reports(username: str, filter_status: str = "All"):
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    c = conn.cursor()

    if filter_status == "In Progress":
        c.execute(
            "SELECT * FROM reports WHERE username = ? AND status != 'Fixed' ORDER BY timestamp DESC",
            (username,)
        )
    elif filter_status == "Resolved":
        c.execute(
            "SELECT * FROM reports WHERE username = ? AND status = 'Fixed' ORDER BY timestamp DESC",
            (username,)
        )
    else:
        c.execute(
            "SELECT * FROM reports WHERE username = ? ORDER BY timestamp DESC",
            (username,)
        )

    rows = [dict(r) for r in c.fetchall()]
    conn.close()
    return rows

def run_predict_script(raw_img_path: str, conf: float = 0.15):
    """Runs predict.py using the active .venv Python executable and parses detections."""
    counts = {
        "Pothole": 0,
        "Alligator Crack": 0,
        "Transverse Crack": 0,
        "Longitudinal Crack": 0,
    }

    cmd = [sys.executable, PREDICT_SCRIPT, raw_img_path, "--conf", str(conf)]
    result = subprocess.run(cmd, capture_output=True, text=True)
    full_output = (result.stdout or "") + "\n" + (result.stderr or "")

    saved_dir = None
    match = re.search(r"Annotated images saved to:\s*(.+)", full_output)
    if not match:
        match = re.search(r"Results saved to\s*(.+)", full_output)
    if match:
        saved_dir = match.group(1).strip()

    predicted_img_path = raw_img_path
    if saved_dir and os.path.isdir(saved_dir):
        imgs = [
            os.path.join(saved_dir, f)
            for f in os.listdir(saved_dir)
            if f.lower().endswith((".jpg", ".jpeg", ".png"))
        ]
        if imgs:
            predicted_img_path = imgs[0]
    else:
        all_preds = glob.glob(os.path.join(PREDICTIONS_DIR, "**", "*.*"), recursive=True)
        img_preds = [f for f in all_preds if f.lower().endswith((".jpg", ".jpeg", ".png"))]
        if img_preds:
            predicted_img_path = max(img_preds, key=os.path.getmtime)

    for line in full_output.splitlines():
        line_low = line.strip().lower()
        if "box xyxy" in line_low or re.search(r":\s*0\.\d+", line_low):
            if "pothole" in line_low or "porthole" in line_low:
                counts["Pothole"] += 1
            elif "alligator" in line_low:
                counts["Alligator Crack"] += 1
            elif "transverse" in line_low:
                counts["Transverse Crack"] += 1
            elif "longitudinal" in line_low:
                counts["Longitudinal Crack"] += 1

    return predicted_img_path, counts


def determine_severity(counts: dict) -> str:
    if counts.get("Pothole", 0) > 0 or counts.get("Alligator Crack", 0) > 0:
        return "High Priority"
    elif counts.get("Transverse Crack", 0) > 0:
        return "Moderate Priority"
    elif counts.get("Longitudinal Crack", 0) > 0:
        return "Low Priority"
    return "No Hazards Detected"


@st.dialog("📋 My Submissions", width="large")
def open_submissions_drawer(username: str):
    all_reports = get_citizen_reports(username, "All")
    in_prog = [r for r in all_reports if r["status"] != "Fixed"]
    resolved = [r for r in all_reports if r["status"] == "Fixed"]

    tab_choice = st.radio(
        "Filter",
        [
            f"All ({len(all_reports)})",
            f"In Progress ({len(in_prog)})",
            f"Resolved ({len(resolved)})"
        ],
        horizontal=True,
        label_visibility="collapsed"
    )

    if tab_choice.startswith("In Progress"):
        items = in_prog
    elif tab_choice.startswith("Resolved"):
        items = resolved
    else:
        items = all_reports

    if not items:
        st.info("You haven't submitted any road reports in this category yet.")
        return

    steps = ["Submitted", "AI Verified", "Assigned to Dept", "Fixed"]

    for item in items:
        with st.container(border=True):
            c1, c2 = st.columns([1, 2.4], vertical_alignment="center")
            with c1:
                if item["annotated_image_path"] and os.path.exists(item["annotated_image_path"]):
                    st.image(item["annotated_image_path"], width="stretch")
                else:
                    st.caption("Preview unavailable")

            with c2:
                head_l, head_r = st.columns([2, 1])
                with head_l:
                    st.markdown(f"**Ticket ID: `{item['ticket_id']}`**")
                    st.caption(f"📍 {item['location']} • 🕒 {item['timestamp']}")
                with head_r:
                    color = "#15803D" if item["status"] == "Fixed" else "#B45309"
                    bg = "#DCFCE7" if item["status"] == "Fixed" else "#FEF3C7"
                    st.markdown(
                        f"<div style='text-align:right;'><span style='background:{bg}; color:{color}; "
                        f"padding:4px 10px; border-radius:999px; font-weight:600; font-size:0.8rem;'>"
                        f"{item['status']}</span></div>",
                        unsafe_allow_html=True
                    )

                st.markdown(f"**Assessment:** {item['detections_summary']}")
                if item["notes"]:
                    st.caption(f"Notes: {item['notes']}")

                curr_idx = steps.index(item["status"]) if item["status"] in steps else 1
                st.progress((curr_idx + 1) / len(steps))
                s_cols = st.columns(4)
                for idx, step_label in enumerate(steps):
                    with s_cols[idx]:
                        if idx <= curr_idx:
                            st.markdown(f"<span style='color:#1D4ED8; font-weight:700; font-size:0.78rem;'>✓ {step_label}</span>", unsafe_allow_html=True)
                        else:
                            st.markdown(f"<span style='color:#94A3B8; font-size:0.78rem;'>○ {step_label}</span>", unsafe_allow_html=True)

def _render_citizen_ui(username=None, email=None):
    init_reports_table()

    current_user = (
        username
        or st.session_state.get("username")
        or email
        or st.session_state.get("email")
        or "citizen"
    )

    # Top Header Bar
    top_l, top_mid, top_r = st.columns([3.5, 1.2, 0.9], vertical_alignment="center")
    with top_l:
        st.markdown("### 🛣️ **RoadWatch** &nbsp;|&nbsp; <span style='font-size:0.95rem; color:#64748B; font-weight:400;'>Citizen Road Reporting</span>", unsafe_allow_html=True)
    with top_mid:
        my_count = len(get_citizen_reports(current_user, "All"))
        if st.button(f"📋 My Submissions ({my_count})", width="stretch"):
            open_submissions_drawer(current_user)
    with top_r:
        if st.button("Logout", width="stretch"):
            for key in list(st.session_state.keys()):
                del st.session_state[key]
            st.rerun()

    st.divider()

    left_col, right_col = st.columns([1.15, 1], gap="large")

    # --- LEFT COLUMN: UPLOAD & AI BOUNDING BOXES ---
    with left_col:
        st.markdown("#### 1. Upload Road Image")
        source_mode = st.radio(
            "Source",
            ["Upload Image", "Open Camera"],
            horizontal=True,
            label_visibility="collapsed"
        )

        if source_mode == "Upload Image":
            uploaded = st.file_uploader(
                "Drag-and-drop image upload zone",
                type=["jpg", "jpeg", "png"],
                label_visibility="collapsed"
            )
        else:
            uploaded = st.camera_input("Capture road hazard")

        if uploaded is not None:
            img_bytes = uploaded.getvalue()
            img_hash = hashlib.md5(img_bytes).hexdigest()[:10]

            if st.session_state.get("last_img_hash") != img_hash:
                raw_path = os.path.join(TEMP_UPLOAD_DIR, f"input_{img_hash}.jpg")
                raw_img = Image.open(uploaded).convert("RGB")
                raw_img.save(raw_path)

                with st.spinner("Running RoadWatch AI detection..."):
                    pred_path, counts = run_predict_script(raw_path, conf=0.15)
                    st.session_state["last_img_hash"] = img_hash
                    st.session_state["raw_path"] = raw_path
                    st.session_state["pred_path"] = pred_path
                    st.session_state["det_counts"] = counts

            pred_path = st.session_state.get("pred_path", "")
            saved_raw = st.session_state.get("raw_path", "")
            show_boxes = st.toggle("Show AI Bounding Boxes", value=True)
            display_path = pred_path if (show_boxes and os.path.exists(pred_path)) else saved_raw
            if display_path and os.path.exists(display_path):
                st.image(display_path, width="stretch")
        else:
            st.info("👆 Upload a road photo or open your camera to scan for potholes and cracks.")

    # --- RIGHT COLUMN: AI SEVERITY, CLEAN LOCATION INPUT & SUBMIT ---
    with right_col:
        st.markdown("#### 2. Incident Details & Location")

        with st.container(border=True):
            st.markdown("**AI Severity Assessment**")
            if uploaded is not None:
                counts = st.session_state.get("det_counts", {})
                severity = determine_severity(counts)
                total_detected = sum(counts.values())

                if "High" in severity:
                    bg, fg = "#FEE2E2", "#B91C1C"
                elif "Moderate" in severity:
                    bg, fg = "#FEF3C7", "#B45309"
                else:
                    bg, fg = "#DBEAFE", "#1D4ED8"

                label_txt = f"{severity} ({total_detected} Hazards Detected)" if total_detected > 0 else severity
                st.markdown(
                    f"<span style='background:{bg}; color:{fg}; padding:4px 12px; border-radius:999px; "
                    f"font-weight:600; font-size:0.85rem;'>{label_txt}</span>",
                    unsafe_allow_html=True
                )

                pills = "".join(
                    f"<span style='background:#F1F5F9; border:1px solid #CBD5E1; padding:3px 9px; "
                    f"border-radius:8px; font-size:0.8rem; margin-right:6px; display:inline-block; margin-top:8px;'>"
                    f"{k}: <b>{v}</b></span>"
                    for k, v in counts.items()
                )
                st.markdown(pills, unsafe_allow_html=True)
            else:
                st.caption("Upload an image on the left to automatically run AI damage assessment.")

        st.markdown("**Insert Location of Damaged Road**")
        typed_loc = st.text_input(
            "Insert Location of Damaged Road",
            placeholder="e.g., Street Name, Sub-District, District, State Pin Code",
            label_visibility="collapsed"
        )

        notes = st.text_area(
            "Additional Notes (optional)",
            placeholder="Describe exact landmark, lane, or urgency...",
            height=90
        )

        st.markdown("**Road Conditions**")
        rc1, rc2, rc3 = st.columns(3)
        with rc1:
            chk_traffic = st.checkbox("Blocking traffic")
        with rc2:
            chk_water = st.checkbox("Waterlogged")
        with rc3:
            chk_night = st.checkbox("Nighttime")

        st.write("")
        can_submit = (uploaded is not None) and bool(typed_loc.strip())
        if st.button("Submit Official Report", type="primary", width="stretch", disabled=not can_submit):
            ticket_id = f"#RW-{uuid.uuid4().hex[:4].upper()}"
            timestamp = datetime.now().strftime("%b %d, %Y • %I:%M %p")
            counts = st.session_state.get("det_counts", {})
            severity = determine_severity(counts)
            pred_path = st.session_state.get("pred_path", "")

            detected_list = [f"{k} ({v})" for k, v in counts.items() if v > 0]
            summary = ", ".join(detected_list) if detected_list else severity

            cond_list = [
                lbl for lbl, val in [
                    ("Blocking traffic", chk_traffic),
                    ("Waterlogged", chk_water),
                    ("Nighttime", chk_night)
                ] if val
            ]

            save_citizen_report({
                "ticket_id": ticket_id,
                "username": current_user,
                "timestamp": timestamp,
                "location": typed_loc.strip(),
                "latitude": 0.0,
                "longitude": 0.0,
                "severity": severity,
                "detections_summary": summary,
                "notes": notes.strip(),
                "conditions": ", ".join(cond_list),
                "status": "AI Verified",
                "annotated_image_path": pred_path
            })

            st.success(f"✅ Report **{ticket_id}** submitted! Click **My Submissions** in the top right to track status.")
        elif uploaded is not None and not typed_loc.strip():
            st.caption("⚠️ Please enter the location of the damaged road above to enable submission.")


def show_citizen_dashboard(*args, **kwargs):
    if args or kwargs:
        _render_citizen_ui(*args, **kwargs)
        return None
    return _render_citizen_ui


def citizen_dashboard(*args, **kwargs):
    return show_citizen_dashboard(*args, **kwargs)


if __name__ == "__main__":
    st.set_page_config(page_title="RoadWatch Citizen Dashboard", layout="wide")
    _render_citizen_ui()