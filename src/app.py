
"""
FlytBase Drone Security Analyst Agent
Redesigned Streamlit Dashboard

Features:
- Drone monitoring overview and telemetry
- Security alerts and event monitoring
- Processed frames and object detections
- AI-powered frame analysis
- AI-generated monitoring summary
- Grounded historical AI Q&A
- Historical search with date/time filters
"""

import json
import html
from datetime import datetime, time, timedelta, timezone

import streamlit as st

from src.storage import (
    init_db,
    get_frames,
    get_objects,
    get_events,
    get_alerts,
)
from src.simulator import seed_simulated_session
from src.frame_processor import process_frames
from src.alert_engine import process_security_rules
from src.search import search_frames

from src.ai_analysis import (
    analyze_frame_with_ai,
    generate_session_summary,
    answer_historical_question,
)


# ============================================================
# PAGE CONFIGURATION
# ============================================================

st.set_page_config(
    page_title="FlytBase | Drone Security Analyst",
    page_icon="🚁",
    layout="wide",
    initial_sidebar_state="expanded",
)


# ============================================================
# CUSTOM DESIGN
# ============================================================

st.markdown(
    """
    <style>

    /* Main application background */

    .stApp {
        background-color: #0b1120;
        color: #e5e7eb;
    }

    [data-testid="stHeader"] {
        background-color: #0b1120;
    }

    [data-testid="stSidebar"] {
        background-color: #111b2e;
        border-right: 1px solid #263449;
    }

    [data-testid="stSidebar"] * {
        color: #e5e7eb;
    }

    /* Main content spacing */

    .block-container {
        padding-top: 2rem;
        padding-bottom: 3rem;
        max-width: 1500px;
    }

    /* Dashboard heading */

    .hero {
        background: linear-gradient(120deg, #172b4d, #1d3557);
        border: 1px solid #314765;
        padding: 27px;
        border-radius: 15px;
        margin-bottom: 25px;
    }

    .hero-title {
        font-size: 29px;
        font-weight: 750;
        color: #ffffff;
        margin-bottom: 7px;
    }

    .hero-subtitle {
        color: #b7c7dc;
        font-size: 14px;
    }

    .section-title {
        font-size: 21px;
        font-weight: 700;
        color: #f1f5f9;
        margin-top: 15px;
        margin-bottom: 15px;
    }

    /* Metric cards */

    [data-testid="stMetric"] {
        background: #172438;
        border: 1px solid #2b3e58;
        border-radius: 12px;
        padding: 18px;
    }

    [data-testid="stMetricLabel"] {
        color: #aebed2 !important;
    }

    [data-testid="stMetricValue"] {
        color: #ffffff !important;
        font-weight: 700;
    }

    /* Expanders */

    [data-testid="stExpander"] {
        background-color: #142136;
        border: 1px solid #2b3e58;
        border-radius: 10px;
        margin-bottom: 10px;
    }

    /* Buttons */

    .stButton > button {
        border-radius: 8px;
        font-weight: 600;
        min-height: 40px;
    }

    .stButton > button[kind="primary"] {
        background-color: #3569e8;
        border: none;
        color: white;
    }

    .stButton > button[kind="primary"]:hover {
        background-color: #2455c9;
    }

    /* Input fields */

    .stTextInput input,
    .stTextArea textarea {
        background-color: #172438;
        color: #ffffff;
        border: 1px solid #344861;
        border-radius: 7px;
    }

    [data-baseweb="select"] > div {
        background-color: #172438;
        border-color: #344861;
    }

    /* Custom information cards */

    .info-card {
        background: #172438;
        border: 1px solid #2b3e58;
        border-radius: 11px;
        padding: 18px;
        margin-bottom: 12px;
    }

    .info-label {
        color: #94a9c4;
        font-size: 12px;
        text-transform: uppercase;
        letter-spacing: 0.7px;
    }

    .info-value {
        color: #f8fafc;
        font-size: 21px;
        font-weight: 700;
        margin-top: 7px;
    }

    .alert-high {
        background: #351e2a;
        border-left: 5px solid #ef4444;
        border-radius: 9px;
        padding: 17px;
        margin-bottom: 13px;
    }

    .alert-medium {
        background: #382e1c;
        border-left: 5px solid #f59e0b;
        border-radius: 9px;
        padding: 17px;
        margin-bottom: 13px;
    }

    .alert-low {
        background: #18352e;
        border-left: 5px solid #22c55e;
        border-radius: 9px;
        padding: 17px;
        margin-bottom: 13px;
    }

    .muted {
        color: #9aabc0;
        font-size: 13px;
    }

    .status-online {
        color: #4ade80;
        font-weight: 700;
    }

    .status-offline {
        color: #f87171;
        font-weight: 700;
    }

    /* Divider */

    hr {
        border-color: #293950;
    }

    </style>
    """,
    unsafe_allow_html=True,
)


# ============================================================
# DATABASE INITIALIZATION
# ============================================================

def initialize_app_data():
    """Initialize SQLite and create sample data if database is empty."""

    init_db()

    frames = get_frames()

    if not frames:
        seed_simulated_session()
        process_frames()
        process_security_rules()


initialize_app_data()


# ============================================================
# HELPER FUNCTIONS
# ============================================================

def parse_telemetry(frame):
    """Safely parse frame telemetry."""

    raw = frame.get("telemetry_json")

    if not raw:
        return {}

    try:
        return json.loads(raw)
    except (json.JSONDecodeError, TypeError):
        return {}


def format_timestamp(timestamp):
    """Format timestamp for dashboard display."""

    if not timestamp:
        return "N/A"

    try:
        return timestamp[:19].replace("T", " ")
    except (TypeError, IndexError):
        return str(timestamp)


def display_empty_state(message):
    """Display a consistent empty state."""

    st.info(message)


def display_ai_result(result):
    """Display structured AI frame analysis."""

    st.markdown("#### AI Analysis Results")

    risk = str(result.get("risk_level", "low")).lower()

    risk_display = {
        "high": "🔴 HIGH",
        "medium": "🟠 MEDIUM",
        "low": "🟢 LOW",
    }.get(risk, "⚪ UNKNOWN")

    col1, col2 = st.columns(2)

    with col1:
        st.metric("AI Risk Assessment", risk_display)

    with col2:
        objects = result.get("objects_detected", [])
        st.metric("AI Objects Identified", len(objects))

    st.markdown("**Objects identified**")

    if objects:
        st.write(", ".join(str(obj) for obj in objects))
    else:
        st.write("No objects identified.")

    st.markdown("**Activity observation**")
    st.write(result.get("activity", "Not available"))

    st.markdown("**Security relevance**")
    st.write(result.get("security_relevance", "Not available"))


# ============================================================
# SIDEBAR NAVIGATION
# ============================================================

with st.sidebar:

    st.markdown("## 🚁 FlytBase")

    st.caption("DRONE SECURITY ANALYST")

    st.divider()

    st.markdown("### Navigation")

    page = st.radio(
        "Select dashboard section",
        [
            "Overview",
            "Security Alerts",
            "Processed Frames",
            "AI Intelligence",
            "Historical Search",
        ],
        label_visibility="collapsed",
    )

    st.divider()

    if st.button("🔄 Refresh Dashboard", use_container_width=True):
        st.rerun()

    st.divider()

    st.markdown("### System Information")

    st.markdown(
        """
        <div class="muted">
        <p>Platform: FlytBase Prototype</p>
        <p>Storage: SQLite</p>
        <p>Monitoring: Simulated Drone Feed</p>
        <p>AI Provider: OpenRouter</p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    st.divider()

    st.caption("Drone Security Monitoring System")


# ============================================================
# LOAD DASHBOARD DATA
# ============================================================

frames = get_frames()
objects = get_objects()
events = get_events()
alerts = get_alerts()

active_alerts = [
    alert for alert in alerts
    if alert.get("resolved") == 0
]

people_count = sum(
    1 for obj in objects
    if obj["object_type"].lower() == "person"
)

vehicle_count = sum(
    1 for obj in objects
    if obj["object_type"].lower() == "vehicle"
)


# ============================================================
# COMMON HEADER
# ============================================================

st.markdown(
    """
    <div class="hero">
        <div class="hero-title">
            🚁 Drone Security Analyst
        </div>
        <div class="hero-subtitle">
            Intelligent aerial monitoring, security event detection,
            telemetry analysis and AI-powered investigation.
        </div>
    </div>
    """,
    unsafe_allow_html=True,
)


# ============================================================
# PAGE 1: OVERVIEW
# ============================================================

if page == "Overview":

    st.markdown(
        '<div class="section-title">📊 Monitoring Overview</div>',
        unsafe_allow_html=True,
    )

    st.caption(
        "A consolidated view of drone activity and property security."
    )

    # Metrics

    col1, col2, col3, col4 = st.columns(4)

    with col1:
        st.metric(
            "Frames Processed",
            len(frames),
        )

    with col2:
        st.metric(
            "People Detected",
            people_count,
        )

    with col3:
        st.metric(
            "Vehicles Detected",
            vehicle_count,
        )

    with col4:
        st.metric(
            "Active Alerts",
            len(active_alerts),
            delta=None,
        )

    st.divider()

    # Latest telemetry

    st.markdown("### 📡 Drone Telemetry")

    if frames:

        latest_frame = frames[-1]
        telemetry = parse_telemetry(latest_frame)

        t1, t2, t3, t4 = st.columns(4)

        with t1:
            st.metric(
                "Drone Status",
                "Monitoring",
            )

        with t2:
            st.metric(
                "Latest Frame",
                f"#{latest_frame['frame_number']}",
            )

        with t3:
            st.metric(
                "Altitude",
                f"{telemetry.get('altitude', 'N/A')} m",
            )

        with t4:
            st.metric(
                "Last Update",
                format_timestamp(latest_frame["timestamp"]),
            )

        st.markdown("#### Latest Drone Details")

        left, right = st.columns([1, 1])

        with left:

            st.markdown("**Latest Frame Description**")

            st.write(latest_frame["description"])

        with right:

            st.markdown("**Telemetry Information**")

            if telemetry:
                st.json(telemetry)
            else:
                display_empty_state(
                    "No telemetry information available."
                )

    else:

        display_empty_state(
            "No drone telemetry data is currently available."
        )

    st.divider()

    # Recent security activity

    st.markdown("### 🚨 Recent Security Activity")

    if alerts:

        for alert in reversed(alerts[-5:]):

            event = next(
                (
                    e for e in events
                    if e["event_id"] == alert.get("event_id")
                ),
                {},
            )

            severity = str(
                event.get("severity", "medium")
            ).lower()

            if severity == "high":
                card_class = "alert-high"
                label = "🔴 HIGH SEVERITY"

            elif severity == "low":
                card_class = "alert-low"
                label = "🟢 LOW SEVERITY"

            else:
                card_class = "alert-medium"
                label = "🟠 MEDIUM SEVERITY"

            st.markdown(
                f"""
                <div class="{card_class}">
                    <strong>{label}</strong>
                    <h4>{html.escape(str(alert['alert_type']))}</h4>
                    <p>{html.escape(str(alert['message']))}</p>
                    <div class="muted">
                        {html.escape(format_timestamp(alert['timestamp']))}
                    </div>
                </div>
                """,
                unsafe_allow_html=True,
            )

    else:

        st.success("No security alerts have been generated.")


# ============================================================
# PAGE 2: SECURITY ALERTS
# ============================================================

elif page == "Security Alerts":

    st.markdown(
        '<div class="section-title">🚨 Security Alerts Center</div>',
        unsafe_allow_html=True,
    )

    st.caption(
        "Security alerts generated through deterministic security rules."
    )

    high_count = 0
    medium_count = 0
    low_count = 0

    event_map = {
        event["event_id"]: event
        for event in events
    }

    for alert in alerts:

        event = event_map.get(
            alert.get("event_id"),
            {},
        )

        severity = str(
            event.get("severity", "medium")
        ).lower()

        if severity == "high":
            high_count += 1

        elif severity == "low":
            low_count += 1

        else:
            medium_count += 1

    c1, c2, c3, c4 = st.columns(4)

    c1.metric("Total Alerts", len(alerts))
    c2.metric("High Severity", high_count)
    c3.metric("Medium Severity", medium_count)
    c4.metric("Low Severity", low_count)

    st.divider()

    filter_severity = st.selectbox(
        "Filter by severity",
        ["All", "High", "Medium", "Low"],
    )

    filter_status = st.selectbox(
        "Filter by alert status",
        ["All", "Active", "Resolved"],
    )

    if not alerts:

        display_empty_state(
            "No security alerts are available."
        )

    else:

        filtered_alerts = list(reversed(alerts))

        for alert in filtered_alerts:

            event = event_map.get(
                alert.get("event_id"),
                {},
            )

            severity = str(
                event.get("severity", "medium")
            ).lower()

            if (
                filter_severity != "All"
                and severity != filter_severity.lower()
            ):
                continue

            resolved = alert.get("resolved", 0) == 1

            if filter_status == "Active" and resolved:
                continue

            if filter_status == "Resolved" and not resolved:
                continue

            if severity == "high":
                card_class = "alert-high"
                label = "🔴 HIGH"

            elif severity == "low":
                card_class = "alert-low"
                label = "🟢 LOW"

            else:
                card_class = "alert-medium"
                label = "🟠 MEDIUM"

            status_text = "Resolved" if resolved else "Active"

            st.markdown(
                f"""
                <div class="{card_class}">
                    <strong>{label} SEVERITY</strong>
                    <h3>{html.escape(str(alert['alert_type']).replace('_', ' ').title())}</h3>
                    <p><b>Message:</b> {html.escape(str(alert['message']))}</p>
                    <p><b>Event Context:</b> {html.escape(str(event.get('description', 'N/A')))}</p>
                    <p><b>Timestamp:</b> {html.escape(format_timestamp(alert['timestamp']))}</p>
                    <p><b>Status:</b> {status_text}</p>
                </div>
                """,
                unsafe_allow_html=True,
            )


# ============================================================
# PAGE 3: PROCESSED FRAMES
# ============================================================

elif page == "Processed Frames":

    st.markdown(
        '<div class="section-title">🎞️ Processed Video Frames</div>',
        unsafe_allow_html=True,
    )

    st.caption(
        "Review simulated camera frame descriptions, extracted objects and telemetry."
    )

    if not frames:

        display_empty_state("No processed frames available.")

    else:

        st.metric("Total Indexed Frames", len(frames))

        st.divider()

        search_text = st.text_input(
            "🔍 Find a frame by description",
            placeholder="Search for person, vehicle, entrance...",
        )

        matching_frames = frames

        if search_text.strip():

            matching_frames = [
                frame for frame in frames
                if search_text.lower()
                in frame["description"].lower()
            ]

        st.caption(
            f"Showing {len(matching_frames)} frame(s)"
        )

        for frame in reversed(matching_frames):

            frame_id = frame["frame_id"]

            with st.expander(
                f"🎥 Frame #{frame['frame_number']}  |  "
                f"{format_timestamp(frame['timestamp'])}",
                expanded=False,
            ):

                st.markdown("#### Frame Description")

                st.write(frame["description"])

                frame_objects = get_objects(
                    frame_id=frame_id
                )

                st.markdown("#### Detected Objects")

                if frame_objects:

                    object_cols = st.columns(
                        min(len(frame_objects), 3)
                    )

                    for index, obj in enumerate(frame_objects):

                        with object_cols[index % len(object_cols)]:

                            confidence = obj.get("confidence")

                            confidence_text = (
                                f"{confidence * 100:.1f}%"
                                if confidence is not None
                                else "N/A"
                            )

                            st.markdown(
                                f"""
                                <div class="info-card">
                                    <div class="info-label">Detected Object</div>
                                    <div class="info-value">
                                        🔍 {html.escape(str(obj['object_type']).title())}
                                    </div>
                                    <p class="muted">
                                        Confidence: {confidence_text}
                                    </p>
                                </div>
                                """,
                                unsafe_allow_html=True,
                            )

                else:

                    st.caption("No objects detected in this frame.")

                st.markdown("#### Frame Telemetry")

                telemetry = parse_telemetry(frame)

                if telemetry:
                    st.json(telemetry)
                else:
                    st.caption("Telemetry unavailable.")

                st.divider()

                # AI analysis

                st.markdown("#### 🤖 AI Frame Analysis")

                cache_key = f"ai_frame_{frame_id}"

                if cache_key not in st.session_state:
                    st.session_state[cache_key] = None

                if st.button(
                    "✨ Analyze Frame with AI",
                    key=f"analyze_button_{frame_id}",
                    type="primary",
                ):

                    with st.spinner(
                        "AI is analyzing the frame description..."
                    ):

                        try:

                            result = analyze_frame_with_ai(
                                frame["description"]
                            )

                            st.session_state[cache_key] = result

                        except Exception as error:

                            st.error(
                                f"AI analysis failed: {error}"
                            )

                if st.session_state.get(cache_key):

                    display_ai_result(
                        st.session_state[cache_key]
                    )


# ============================================================
# PAGE 4: AI INTELLIGENCE
# ============================================================

elif page == "AI Intelligence":

    st.markdown(
        '<div class="section-title">🤖 AI Intelligence Center</div>',
        unsafe_allow_html=True,
    )

    st.caption(
        "AI-powered monitoring summaries and historical investigation."
    )

    # --------------------------------------------------------
    # AI SESSION SUMMARY
    # --------------------------------------------------------

    st.markdown("### 📋 AI Monitoring Session Summary")

    st.write(
        "Generate an executive overview based on the stored monitoring records."
    )

    if st.button(
        "✨ Generate AI Session Summary",
        type="primary",
    ):

        with st.spinner(
            "Generating monitoring summary..."
        ):

            try:

                summary = generate_session_summary()

                st.session_state["session_summary"] = summary

            except Exception as error:

                st.error(
                    f"Unable to generate summary: {error}"
                )

    if st.session_state.get("session_summary"):

        st.markdown(
            """
            <div class="info-card">
                <h4>📊 Monitoring Executive Summary</h4>
            </div>
            """,
            unsafe_allow_html=True,
        )

        st.info(
            st.session_state["session_summary"]
        )

    st.divider()

    # --------------------------------------------------------
    # HISTORICAL AI Q&A
    # --------------------------------------------------------

    st.markdown("### 💬 Historical AI Investigation")

    st.write(
        "Ask questions about previously stored surveillance records."
    )

    st.caption(
        "Answers are grounded in the available SQLite surveillance records."
    )

    question = st.text_area(
        "Enter your question",
        placeholder=(
            "Example: Were any people detected near the entrance?"
        ),
        height=100,
        key="historical_question",
    )

    if st.button(
        "🔍 Ask AI Assistant",
        type="primary",
    ):

        if not question.strip():

            st.warning("Please enter a question first.")

        else:

            with st.spinner(
                "Searching historical records and generating an answer..."
            ):

                try:

                    answer = answer_historical_question(
                        question.strip()
                    )

                    st.session_state["last_ai_question"] = question.strip()
                    st.session_state["last_ai_answer"] = answer

                except Exception as error:

                    st.error(
                        f"Historical investigation failed: {error}"
                    )

    if st.session_state.get("last_ai_answer"):

        st.markdown("#### Investigation Result")

        st.markdown(
            f"**Question:** {st.session_state['last_ai_question']}"
        )

        st.info(
            st.session_state["last_ai_answer"]
        )


# ============================================================
# PAGE 5: HISTORICAL SEARCH
# ============================================================

elif page == "Historical Search":

    st.markdown(
        '<div class="section-title">🔍 Historical Frame Search</div>',
        unsafe_allow_html=True,
    )

    st.caption(
        "Search previously indexed frames using object types and precise time ranges."
    )

    st.divider()

    # Search filters

    st.markdown("### Search Filters")

    col1, col2 = st.columns(2)

    with col1:

        object_filter = st.selectbox(
            "Detected Object",
            ["All", "person", "vehicle"],
        )

    with col2:

        enable_time_filter = st.checkbox(
            "Enable date and time range",
            value=False,
        )

    start_timestamp = None
    end_timestamp = None

    if enable_time_filter:

        if frames:

            try:

                first_timestamp = datetime.fromisoformat(
                    frames[0]["timestamp"]
                )

                last_timestamp = datetime.fromisoformat(
                    frames[-1]["timestamp"]
                )

                if first_timestamp.tzinfo is None:
                    first_timestamp = first_timestamp.replace(
                        tzinfo=timezone.utc
                    )

                if last_timestamp.tzinfo is None:
                    last_timestamp = last_timestamp.replace(
                        tzinfo=timezone.utc
                    )

            except (ValueError, TypeError):

                first_timestamp = datetime.now(timezone.utc)
                last_timestamp = datetime.now(timezone.utc)

        else:

            first_timestamp = datetime.now(timezone.utc)
            last_timestamp = datetime.now(timezone.utc)

        st.markdown("#### Select Time Range")

        c1, c2 = st.columns(2)

        with c1:

            start_date = st.date_input(
                "Start Date",
                value=first_timestamp.date(),
                key="search_start_date",
            )

            start_time = st.time_input(
                "Start Time",
                value=first_timestamp.time().replace(tzinfo=None),
                step=timedelta(seconds=1),
                key="search_start_time",
            )

        with c2:

            end_date = st.date_input(
                "End Date",
                value=last_timestamp.date(),
                key="search_end_date",
            )

            end_time = st.time_input(
                "End Time",
                value=last_timestamp.time().replace(tzinfo=None),
                step=timedelta(seconds=1),
                key="search_end_time",
            )

        start_datetime = datetime.combine(
            start_date,
            start_time,
            tzinfo=timezone.utc,
        )

        end_datetime = datetime.combine(
            end_date,
            end_time,
            tzinfo=timezone.utc,
        )

        if start_datetime > end_datetime:

            st.error(
                "Start date/time must be earlier than end date/time."
            )

        else:

            start_timestamp = start_datetime.isoformat()
            end_timestamp = end_datetime.isoformat()

    st.divider()

    # Execute search

    if st.button(
        "🔍 Search Historical Records",
        type="primary",
    ):

        if (
            enable_time_filter
            and start_timestamp is None
        ):

            st.warning(
                "Please provide a valid time range."
            )

        else:

            with st.spinner("Searching historical records..."):

                try:

                    results = search_frames(
                        object_type=(
                            None
                            if object_filter == "All"
                            else object_filter
                        ),
                        start_time=start_timestamp,
                        end_time=end_timestamp,
                    )

                    st.session_state["historical_results"] = results

                except Exception as error:

                    st.error(
                        f"Search failed: {error}"
                    )

    # Display results

    if "historical_results" in st.session_state:

        results = st.session_state["historical_results"]

        st.divider()

        st.markdown(
            f"### Search Results: {len(results)} Matching Frames"
        )

        if results:

            for result in reversed(results):

                with st.expander(
                    f"📁 Frame #{result['frame_number']} | "
                    f"{format_timestamp(result['timestamp'])}"
                ):

                    st.markdown("**Description**")

                    st.write(result["description"])

                    detected = result.get(
                        "detected_objects",
                        [],
                    )

                    st.markdown("**Detected Objects**")

                    if detected:

                        object_names = [
                            obj["object_type"]
                            for obj in detected
                        ]

                        st.write(
                            ", ".join(object_names)
                        )

                    else:

                        st.caption("No detected objects.")

                    st.markdown("**Telemetry**")

                    telemetry = result.get(
                        "telemetry",
                        {},
                    )

                    if telemetry:
                        st.json(telemetry)
                    else:
                        st.caption("No telemetry available.")

        else:

            st.info(
                "No frames matched the selected search criteria."
            )


# ============================================================
# FOOTER
# ============================================================

st.divider()

st.markdown(
    """
    <div style="text-align:center; padding:10px;">
        <p style="color:#8193aa; font-size:12px;">
            FlytBase Drone Security Analyst Agent
            &nbsp;|&nbsp;
            AI-Assisted Security Monitoring Prototype
        </p>
        <p style="color:#64748b; font-size:11px;">
            Simulated telemetry and frame descriptions.
            Security alerts are generated using deterministic rules.
        </p>
    </div>
    """,
    unsafe_allow_html=True,
)
