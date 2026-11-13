from __future__ import annotations

import json
from pathlib import Path

import pandas as pd
import streamlit as st

from studebude import MatchConfig, Student, match_students
from studebude.sample_data import BLOCKS, DAYS, frame_to_students, generate_students, students_to_frame


ROOT = Path(__file__).resolve().parent
DATA_DIR = ROOT / "data"

st.set_page_config(
    page_title="studEbudE Group Lab",
    page_icon="🧩",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown(
    """
    <style>
    .stApp { background: linear-gradient(150deg, #fffdf8 0%, #f6f2ff 55%, #eef9ff 100%); }
    .hero { padding: 1.4rem 1.6rem; border-radius: 22px; color: white;
            background: linear-gradient(115deg, #7357ff, #2e9cca); margin-bottom: 1rem;
            box-shadow: 0 12px 32px rgba(82, 64, 180, .20); }
    .hero h1 { margin: 0; font-size: 2.25rem; }
    .hero p { margin: .35rem 0 0; opacity: .94; font-size: 1.05rem; }
    .pill { display:inline-block; padding:.25rem .65rem; margin:.15rem; border-radius:999px;
            background:#eee9ff; color:#4436a5; font-weight:600; font-size:.84rem; }
    .group-card { border:1px solid #ddd6ff; background:rgba(255,255,255,.86); padding:1rem;
                  border-radius:18px; margin:.4rem 0; }
    div[data-testid="stMetric"] { background: rgba(255,255,255,.78); border: 1px solid #e5dfff;
                                  padding: .65rem; border-radius: 16px; }
    </style>
    <div class="hero">
      <h1>🧩 studEbudE Group Lab</h1>
      <p>A playful quiz, feasibility-first group matcher, and explainable instructor dashboard.</p>
    </div>
    """,
    unsafe_allow_html=True,
)


def default_grid() -> pd.DataFrame:
    return pd.DataFrame("Unavailable", index=DAYS, columns=BLOCKS)


def availability_from_grid(grid: pd.DataFrame) -> dict[str, int]:
    levels = {"Unavailable": 0, "If needed": 1, "Available": 2, "Preferred": 3}
    return {
        f"{day} {block}": levels[str(grid.loc[day, block])]
        for day in DAYS
        for block in BLOCKS
    }


def quiz_tab() -> None:
    st.subheader("Student matching quiz")
    st.caption("Your answers help create a group that can actually meet. This is not graded.")

    with st.form("student_quiz", clear_on_submit=False):
        left, right = st.columns(2)
        with left:
            student_id = st.text_input("Student ID", placeholder="e.g. EID or S101")
        with right:
            name = st.text_input("Display name", placeholder="e.g. Alex")

        st.markdown("#### 1  Weekly availability")
        st.write("Choose a status for each two-hour block. Start with the times you could genuinely use.")
        grid = st.data_editor(
            default_grid(),
            width="stretch",
            column_config={
                block: st.column_config.SelectboxColumn(
                    block,
                    options=["Unavailable", "If needed", "Available", "Preferred"],
                    required=True,
                )
                for block in BLOCKS
            },
            key="quiz_availability",
        )
        min_meeting = st.radio(
            "Shortest useful meeting",
            [30, 60, 90, 120],
            index=1,
            horizontal=True,
            format_func=lambda value: f"{value} min",
        )

        st.markdown("#### 2  Format and location")
        format_cols = st.columns(3)
        meeting_formats = {}
        for column, mode in zip(format_cols, ["In person", "Online", "Hybrid"]):
            with column:
                answer = st.selectbox(
                    mode,
                    ["Unacceptable", "Acceptable", "Preferred"],
                    index=1,
                    key=f"format_{mode}",
                )
                meeting_formats[mode] = {"Unacceptable": 0, "Acceptable": 1, "Preferred": 2}[answer]
        locations = st.multiselect(
            "Acceptable meeting locations",
            ["Main campus", "Campus library", "Student center", "Residence study spaces", "Online"],
            default=["Campus library", "Online"],
        )

        st.markdown("#### 3  Subject experience")
        experience = st.select_slider(
            "Formal experience",
            options=[0, 1, 2, 3],
            value=1,
            format_func=lambda value: ["None", "Some exposure", "One relevant course", "Multiple courses / substantial experience"][value],
        )
        comfort = st.select_slider(
            "Comfort with prerequisites",
            options=[0, 1, 2, 3],
            value=1,
            format_func=lambda value: ["Not yet comfortable", "Somewhat comfortable", "Comfortable", "Very comfortable"][value],
        )

        st.markdown("#### 4  Leadership preference")
        leadership_label = st.radio(
            "Which sounds most like you?",
            ["Prefer to coordinate", "Willing when needed", "Prefer a supporting role", "No preference"],
        )
        leadership = {
            "Prefer to coordinate": "prefer_to_coordinate",
            "Willing when needed": "willing",
            "Prefer a supporting role": "supporting_role",
            "No preference": "no_preference",
        }[leadership_label]
        rotate_roles = st.checkbox("I am willing to rotate coordination, notes, and progress tracking", value=True)

        st.markdown("#### 5  Learning preference")
        vark = st.multiselect(
            "Select up to two preferences",
            ["Visual", "Aural", "Read/write", "Kinesthetic"],
            max_selections=2,
            help="This is a low-weight tie-breaker, not a claim that you can learn through only one approach.",
        )

        submitted = st.form_submit_button("Save my quiz response ✨", type="primary", width="stretch")

    optional_col, note_col = st.columns([1, 3])
    with optional_col:
        st.button(
            "Optional course diagnostic",
            disabled=True,
            help="Implementation placeholder for a future separate diagnostic.",
            width="stretch",
        )
    with note_col:
        st.caption("Future placeholder only — it is not part of the current quiz or matching score.")

    if submitted:
        if not student_id or not name:
            st.error("Please enter both a student ID and display name.")
        elif not locations:
            st.error("Please choose at least one acceptable location.")
        elif not any(value > 0 for value in availability_from_grid(grid).values()):
            st.error("Please mark at least one time as If needed, Available, or Preferred.")
        else:
            response = Student(
                student_id=student_id,
                name=name,
                availability=availability_from_grid(grid),
                meeting_formats=meeting_formats,
                locations=set(locations),
                min_meeting_minutes=min_meeting,
                experience=experience,
                comfort=comfort,
                leadership=leadership,
                rotate_roles=rotate_roles,
                vark={value.lower() for value in vark},
            )
            saved = st.session_state.setdefault("quiz_responses", {})
            saved[response.student_id] = response
            st.success(f"Saved {name}'s response. This browser session now contains {len(saved)} response(s).")


def load_frame(upload, sample_name: str, session_students: dict[str, Student]) -> pd.DataFrame:
    if upload is not None:
        if upload.name.lower().endswith(".json"):
            payload = json.load(upload)
            records = payload.get("students", payload) if isinstance(payload, dict) else payload
            return students_to_frame([Student.from_dict(record) for record in records])
        return pd.read_csv(upload)
    sample_path = DATA_DIR / sample_name
    frame = pd.read_csv(sample_path)
    if session_students:
        frame = pd.concat([frame, students_to_frame(session_students.values())], ignore_index=True)
    return frame


def result_tables(result) -> tuple[pd.DataFrame, pd.DataFrame]:
    group_rows = []
    member_rows = []
    for group in result.groups:
        group_rows.append(
            {
                "Group": group.group_id,
                "Size": len(group.student_ids),
                "Feasible": group.feasible,
                "Shared slots": len(group.common_slots),
                "Formats": ", ".join(group.common_formats),
                "Locations": ", ".join(group.common_locations),
                "Experience mean": round(group.experience_mean, 2),
                "Leader covered": group.leadership_covered,
                "VARK tie score": round(group.vark_score, 2),
                "Group score": round(group.group_score, 3),
                "Warnings": "; ".join(group.violations),
            }
        )
        for student_id, name in zip(group.student_ids, group.student_names):
            member_rows.append({"Group": group.group_id, "Student ID": student_id, "Name": name})
    return pd.DataFrame(group_rows), pd.DataFrame(member_rows)


def dashboard_tab() -> None:
    st.subheader("Instructor matching dashboard")
    st.caption("Upload quiz data or run the bundled sample cohort. Hard feasibility is optimized before preferences.")

    with st.sidebar:
        st.header("Matching settings")
        sample_name = st.selectbox(
            "Bundled dataset",
            ["sample_students_32.csv", "sample_students_64.csv", "sample_students_96.csv", "challenging_students_37.csv"],
            index=1,
        )
        group_size = st.slider("Target group size", 3, 6, 4)
        required_slots = st.slider("Required shared meeting blocks", 1, 3, 1)
        restarts = st.slider("Search restarts", 10, 120, 45, step=5)
        vark_enabled = st.toggle("Use VARK as final tie-breaker", value=True)
        diagnostic_enabled = st.toggle(
            "Use optional diagnostic scores",
            value=False,
            help="Only enable after the separate course diagnostic is implemented.",
        )

    upload = st.file_uploader("Upload student responses", type=["csv", "json"])
    session_students = st.session_state.get("quiz_responses", {})
    frame = load_frame(upload, sample_name, session_students)

    preview_col, run_col = st.columns([3, 1])
    with preview_col:
        st.info(f"Ready to match **{len(frame)} students**. Session quiz responses added: **{len(session_students)}**.")
    with run_col:
        run = st.button("Run matching 🚀", type="primary", width="stretch")

    with st.expander("Preview input data"):
        st.dataframe(frame[["student_id", "name", "experience", "leadership", "vark"]].head(20), width="stretch")

    if run:
        students = frame_to_students(frame)
        config = MatchConfig(
            group_size=group_size,
            required_common_slots=required_slots,
            restarts=restarts,
            local_search_steps=350,
            random_seed=42,
            use_diagnostic=diagnostic_enabled,
            use_vark_tiebreaker=vark_enabled,
        )
        with st.spinner("Testing candidate groups and improving swaps..."):
            result = match_students(students, config)
        st.session_state["match_result"] = result

    result = st.session_state.get("match_result")
    if result is None:
        st.markdown("##### What the dashboard will show")
        st.write("Feasible group count, shared schedules, experience balance, leadership coverage, match explanations, and downloadable assignments.")
        return

    group_frame, member_frame = result_tables(result)
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Groups", len(result.groups))
    c2.metric("Fully feasible", int(group_frame["Feasible"].sum()))
    c3.metric("Students assigned", len(result.assignment))
    c4.metric("Flagged constraints", result.total_violations)

    if result.feasible:
        st.success("Every generated group satisfies the required schedule, format, and location constraints.")
    else:
        st.warning("Some groups require instructor review. The algorithm returned the least-violating result it found.")
    for warning in result.warnings:
        st.caption("⚠️ " + warning)

    chart_col, table_col = st.columns([1, 2])
    with chart_col:
        st.markdown("##### Experience balance")
        st.bar_chart(group_frame.set_index("Group")["Experience mean"], horizontal=True)
    with table_col:
        st.markdown("##### Group summary")
        st.dataframe(group_frame, width="stretch", hide_index=True)

    st.markdown("### Group cards")
    for group in result.groups:
        icon = "✅" if group.feasible else "⚠️"
        with st.expander(f"{icon} Group {group.group_id} · {', '.join(group.student_names)}"):
            pills = "".join(f'<span class="pill">{item}</span>' for item in group.explanation)
            st.markdown(pills, unsafe_allow_html=True)
            if group.violations:
                st.error(" | ".join(group.violations))
            st.write("**Common times:**", ", ".join(group.common_slots) or "None")
            st.write("**Common formats:**", ", ".join(group.common_formats) or "None")
            st.write("**Common locations:**", ", ".join(group.common_locations) or "None")

    st.markdown("### Export")
    export_left, export_right = st.columns(2)
    with export_left:
        st.download_button(
            "Download assignments CSV",
            member_frame.to_csv(index=False),
            "studebude_assignments.csv",
            "text/csv",
            width="stretch",
        )
    with export_right:
        st.download_button(
            "Download full audit JSON",
            json.dumps(result.to_dict(), indent=2),
            "studebude_match_audit.json",
            "application/json",
            width="stretch",
        )


quiz, dashboard, about = st.tabs(["📝 Student quiz", "📊 Matching dashboard", "🧠 How it works"])
with quiz:
    quiz_tab()
with dashboard:
    dashboard_tab()
with about:
    st.subheader("Matching order")
    st.markdown(
        """
        1. **Feasibility:** shared time, meeting format, and location.
        2. **Schedule resilience:** more shared blocks and stronger availability ratings.
        3. **Academic balance:** keep group experience means close to the class mean.
        4. **Leadership coverage:** prefer one willing coordinator per group.
        5. **VARK tie-break:** used only after the more defensible criteria above.

        The app always returns an auditable result. If a perfect partition is impossible, it flags the exact groups and constraints requiring review rather than silently forcing a match.
        """
    )

