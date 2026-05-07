"""
layout.py — Shared sidebar + navigation for every page.

Call render_sidebar() at the TOP of every page, after st.set_page_config().
"""

import streamlit as st

# ── Page registry ──────────────────────────────────────────────────
# st.switch_page() needs the path relative to the project root,
# matching the real filename exactly. One place to update = no typos.

PAGES = {
    "🏠 Home":             "app.py",
    "📊 Progress Tracker": "pages/1_Progress_Tracker.py",
    "✅ Tasks":            "pages/2_Tasks.py",
    "🔍 Review":           "pages/3_Review.py",
}


def render_sidebar() -> None:
    """Stable sidebar: branding + nav links + active path selector."""
    with st.sidebar:
        st.markdown(
            "<h2 style='margin-bottom:0'>🎓 LearnPath</h2>",
            unsafe_allow_html=True,
        )
        st.caption("AI-powered learning paths")
        st.markdown("---")

        st.markdown(
            "<p style='font-size:0.75rem;color:#888;text-transform:uppercase;"
            "letter-spacing:0.1em;margin-bottom:0.4rem'>Navigate</p>",
            unsafe_allow_html=True,
        )
        for label, path in PAGES.items():
            if st.button(label, key=f"nav__{path}", use_container_width=True):
                st.switch_page(path)

        st.markdown("---")
        _render_path_selector()


def _render_path_selector() -> None:
    """Path switcher shared across all pages."""
    from database import get_all_paths  # late import avoids circular deps

    paths = get_all_paths()
    if not paths:
        st.caption("No saved paths yet.\nGenerate one on the Home page.")
        return

    options = {f"{p['topic']} ({p['level']})": p["id"] for p in paths}
    labels  = list(options.keys())

    if "selected_path_id" not in st.session_state:
        st.session_state.selected_path_id = paths[0]["id"]

    current_label = next(
        (lbl for lbl, pid in options.items()
         if pid == st.session_state.selected_path_id),
        labels[0],
    )

    st.markdown(
        "<p style='font-size:0.75rem;color:#888;text-transform:uppercase;"
        "letter-spacing:0.1em;margin-bottom:0.4rem'>Active Path</p>",
        unsafe_allow_html=True,
    )
    chosen = st.selectbox(
        "Active path",
        labels,
        index=labels.index(current_label),
        key="sidebar_path_selector",
        label_visibility="collapsed",
    )
    st.session_state.selected_path_id = options[chosen]


def go_to(page_label: str) -> None:
    """Navigate by human label. Example: go_to('✅ Tasks')"""
    path = PAGES.get(page_label)
    if path:
        st.switch_page(path)
    else:
        st.error(f"Unknown page: {page_label!r}. Valid: {list(PAGES.keys())}")
