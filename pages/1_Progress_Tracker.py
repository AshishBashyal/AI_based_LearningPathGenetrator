"""
pages/1_Progress_Tracker.py — Mark subtopics done, streaks, activity calendar.

Key fixes:
  1. render_sidebar() provides stable nav — no custom columns-based sidebar.
  2. Active path read from st.session_state.selected_path_id (set by sidebar).
  3. All st.switch_page() calls use the paths from layout.PAGES.
"""

import streamlit as st
from layout import render_sidebar, PAGES
from database import (
    init_db, get_path_by_id, get_progress_for_path,
    upsert_subtopic_progress, get_streak, get_study_dates, get_total_study_days,
)
from progress import parse_learning_path, overall_progress, topic_progress

# ── Config must be first ───────────────────────────────────────────
st.set_page_config(
    page_title="Progress Tracker",
    page_icon="📊",
    layout="wide",
)

render_sidebar()
init_db()

# ── CSS ────────────────────────────────────────────────────────────
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Playfair+Display:wght@700&family=DM+Sans:wght@300;400;500&display=swap');
html, body, [class*="css"] { font-family: 'DM Sans', sans-serif; }
.stApp { background: #0c0c0f; color: #e8e4dc; }
#MainMenu, footer, header { visibility: hidden; }
.block-container { padding: 2rem 2rem 4rem; }

.stat-card {
    background: #14141a; border: 1px solid #2a2a35; border-radius: 12px;
    padding: 1.25rem 1.5rem; text-align: center;
}
.stat-value {
    font-family: 'Playfair Display', serif; font-size: 2rem;
    font-weight: 700; color: #c9a96e;
}
.stat-label { font-size: 0.75rem; color: #888; text-transform: uppercase; letter-spacing: 0.1em; }

.topic-card {
    background: #14141a; border: 1px solid #2a2a35; border-radius: 12px;
    padding: 1.25rem 1.5rem; margin-bottom: 1rem;
}
.topic-title {
    font-family: 'Playfair Display', serif; font-size: 1.1rem;
    font-weight: 700; color: #f0ebe0; margin-bottom: 0.5rem;
}
.progress-bar-bg {
    background: #2a2a35; border-radius: 100px; height: 6px; margin: 0.5rem 0 1rem;
}
.progress-bar-fill {
    background: #c9a96e; border-radius: 100px; height: 6px;
}
.page-title {
    font-family: 'Playfair Display', serif; font-size: 2rem;
    font-weight: 700; color: #f0ebe0; margin-bottom: 0.25rem;
}
.page-subtitle { color: #888; font-size: 0.9rem; margin-bottom: 2rem; }
</style>
""", unsafe_allow_html=True)

# ── Guard: need an active path ─────────────────────────────────────
path_id = st.session_state.get("selected_path_id")
if not path_id:
    st.warning("No learning path selected. Generate one on the Home page first.")
    if st.button("← Go to Home"):
        st.switch_page(PAGES["🏠 Home"])
    st.stop()

path = get_path_by_id(path_id)
if not path:
    st.error("Path not found in database.")
    st.stop()

# ── Parse path text ────────────────────────────────────────────────
topics = parse_learning_path(path["path_text"])
if not topics:
    if path["path_text"].startswith("[Groq error]") or path["path_text"].startswith("Error:"):
        st.error("⚠️ This path failed to generate (API error). Please delete it and regenerate on the Home page.")
        if st.button("🗑 Delete this broken path"):
            from database import delete_path
            delete_path(path_id)
            st.session_state.pop("selected_path_id", None)
            st.rerun()
    else:
        st.error("Could not parse the learning path. Try regenerating it.")
    if st.button("← Go to Home"):
        st.switch_page(PAGES["🏠 Home"])
    st.stop()

# ── Load progress from DB ──────────────────────────────────────────
progress_db = get_progress_for_path(path_id)

# ── Stats row ──────────────────────────────────────────────────────
st.markdown(f'<div class="page-title">📊 Progress Tracker</div>', unsafe_allow_html=True)
st.markdown(f'<div class="page-subtitle">{path["topic"]} · {path["level"]} · {path["duration"]}</div>',
            unsafe_allow_html=True)

done, total, pct = overall_progress(topics, progress_db)
streak      = get_streak()
study_days  = get_total_study_days()

c1, c2, c3, c4 = st.columns(4)
for col, value, label in [
    (c1, f"{pct}%",      "Overall Progress"),
    (c2, f"{done}/{total}", "Subtopics Done"),
    (c3, f"{streak}🔥",  "Day Streak"),
    (c4, str(study_days), "Days Studied"),
]:
    with col:
        st.markdown(f"""
        <div class="stat-card">
            <div class="stat-value">{value}</div>
            <div class="stat-label">{label}</div>
        </div>
        """, unsafe_allow_html=True)

st.markdown("<br>", unsafe_allow_html=True)

# ── Activity calendar (simple heatmap) ────────────────────────────
study_dates = set(get_study_dates())
if study_dates:
    with st.expander("📅 Study Activity", expanded=False):
        from datetime import date, timedelta
        today = date.today()
        # Show last 5 weeks as a simple grid
        weeks = []
        day = today - timedelta(days=today.weekday())   # start of current week
        for _ in range(5):
            row = [(day + timedelta(days=d)).isoformat() for d in range(7)]
            weeks.insert(0, row)
            day -= timedelta(weeks=1)

        cols = st.columns(7)
        day_labels = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
        for i, label in enumerate(day_labels):
            cols[i].markdown(f"<center style='color:#666;font-size:11px'>{label}</center>",
                             unsafe_allow_html=True)
        for week in weeks:
            cols = st.columns(7)
            for i, d in enumerate(week):
                color = "#c9a96e" if d in study_dates else "#2a2a35"
                cols[i].markdown(
                    f"<div style='background:{color};border-radius:3px;height:18px;margin:2px'></div>",
                    unsafe_allow_html=True,
                )

st.markdown("---")

# ── Topic-by-topic checklist ───────────────────────────────────────
st.markdown("### Your Topics")

for topic_data in topics:
    t_done, t_total, t_pct = topic_progress(topic_data, progress_db)

    with st.expander(
        f"{topic_data['title']}  —  {t_done}/{t_total} done",
        expanded=(t_pct < 100),
    ):
        st.markdown(
            f"""
            <div class="progress-bar-bg">
                <div class="progress-bar-fill" style="width:{t_pct}%"></div>
            </div>
            """,
            unsafe_allow_html=True,
        )

        for sub in topic_data["subtopics"]:
            key = (topic_data["idx"], sub["idx"])
            current_state = bool(progress_db.get(key, {}).get("is_done", 0))

            # WHY a unique key: Streamlit uses widget keys to track state across reruns.
            # Without a unique key, checkboxes in a loop share state and flicker.
            checked = st.checkbox(
                sub["title"],
                value=current_state,
                key=f"cb_{path_id}_{topic_data['idx']}_{sub['idx']}",
            )

            if checked != current_state:
                upsert_subtopic_progress(
                    path_id   = path_id,
                    main_idx  = topic_data["idx"],
                    main_name = topic_data["title"],
                    sub_idx   = sub["idx"],
                    sub_name  = sub["title"],
                    is_done   = checked,
                )
                st.rerun()  # refresh stats row immediately

# ── Bottom navigation ──────────────────────────────────────────────
st.markdown("---")
b1, b2 = st.columns(2)
with b1:
    if st.button("← Home", use_container_width=True):
        st.switch_page(PAGES["🏠 Home"])
with b2:
    if st.button("Tasks →", use_container_width=True):
        st.switch_page(PAGES["✅ Tasks"])