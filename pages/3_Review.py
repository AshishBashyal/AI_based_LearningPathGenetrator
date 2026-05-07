"""
pages/3_Review.py — File Upload & AI Review (Phase 3)
Upload a .txt, .pdf, .md, .png or .jpg file.
Groq extracts and reviews it, returns structured feedback.
Download the feedback as a PDF.
"""

import sys, os
sys.path.append(os.path.dirname(os.path.dirname(__file__)))

import json
import streamlit as st
from datetime import datetime

from database import (
    init_db, get_all_paths,
    save_submission, get_submissions,
    get_submission_by_id, get_submission_stats,
)
from reviewer import (
    extract_text, review_submission, word_count,
    ASSIGNMENT_TYPES,
)
from pdf_export import generate_review_pdf
from tasks import grade_colour, score_to_grade

st.set_page_config(page_title="AI Review", page_icon="📁", layout="centered")
init_db()

# ── CSS ────────────────────────────────────────────────────────────
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Playfair+Display:wght@700;900&family=DM+Sans:wght@300;400;500&display=swap');
html, body, [class*="css"] { font-family: 'DM Sans', sans-serif; }
.stApp { background: #0c0c0f; color: #e8e4dc; }
#MainMenu, footer, header { visibility: hidden; }
.block-container { padding: 2.5rem 2rem 5rem; max-width: 820px; }

.page-badge {
    display: inline-block; font-size: 11px; font-weight: 500;
    letter-spacing: 0.2em; text-transform: uppercase;
    color: #c9a96e; border: 1px solid #c9a96e44;
    padding: 6px 16px; border-radius: 100px; margin-bottom: 1rem;
}
.page-title {
    font-family: 'Playfair Display', serif; font-size: 2.4rem;
    font-weight: 900; color: #f0ebe0; line-height: 1.1;
    margin: 0 0 0.4rem; letter-spacing: -1px;
}
.page-title span { color: #c9a96e; }
.page-sub { color: #555; font-size: 0.9rem; margin: 0 0 1.8rem; }

.upload-card {
    background: #14141a; border: 2px dashed #2a2a35;
    border-radius: 16px; padding: 2rem; margin: 1rem 0;
    transition: border-color 0.2s;
}
.upload-card:hover { border-color: #c9a96e44; }

.section-label {
    font-size: 10px; font-weight: 500; letter-spacing: 0.18em;
    text-transform: uppercase; color: #444; margin: 1.8rem 0 0.6rem;
}

.stat-card {
    background: #14141a; border: 1px solid #2a2a35;
    border-radius: 14px; padding: 1.2rem 1rem; text-align: center;
}
.stat-num {
    font-family: 'Playfair Display', serif; font-size: 1.9rem;
    font-weight: 700; color: #c9a96e; line-height: 1;
}
.stat-label {
    font-size: 0.7rem; color: #555;
    text-transform: uppercase; letter-spacing: 0.12em; margin-top: 6px;
}

.score-wrap { text-align: center; padding: 2rem 0 1rem; }
.score-big {
    font-family: 'Playfair Display', serif;
    font-size: 4rem; font-weight: 900; line-height: 1;
}
.score-sub { font-size: 0.85rem; color: #555; margin-top: 6px; }

.fb-card {
    background: #14141a; border: 1px solid #2a2a35;
    border-radius: 14px; padding: 1.6rem; margin-bottom: 14px;
}
.fb-label {
    font-size: 10px; font-weight: 500; letter-spacing: 0.18em;
    text-transform: uppercase; color: #444; margin-bottom: 8px;
}
.fb-text { font-size: 0.9rem; color: #b0aba0; line-height: 1.6; }
.tag {
    display: inline-block; font-size: 0.78rem;
    padding: 4px 10px; border-radius: 100px; margin: 3px 4px 3px 0;
}
.tag.green { background: #0d2b1d; color: #4caf82; border: 1px solid #1a4d32; }
.tag.amber { background: #1a1610; color: #c9a96e; border: 1px solid #3a2e1a; }
.tag.red   { background: #1a0f0f; color: #c0504d; border: 1px solid #3d1a1a; }

.aspect-card {
    background: #0c0c0f; border: 1px solid #1e1e26;
    border-radius: 10px; padding: 1rem 1.2rem; margin-bottom: 10px;
}
.aspect-name { font-size: 0.82rem; font-weight: 500; color: #c9a96e; margin-bottom: 4px; }
.aspect-text { font-size: 0.85rem; color: #888; line-height: 1.6; }

.hist-row {
    display: flex; align-items: center; gap: 14px;
    background: #14141a; border: 1px solid #2a2a35;
    border-radius: 10px; padding: 0.9rem 1.1rem; margin-bottom: 8px;
}
.hist-score { font-family: 'Playfair Display', serif; font-size: 1.3rem; font-weight: 700; min-width: 52px; }
.hist-info  { flex: 1; }
.hist-sub   { font-size: 0.88rem; color: #e8e4dc; }
.hist-meta  { font-size: 0.75rem; color: #444; margin-top: 2px; }

.info-chip {
    display: inline-block; font-size: 0.75rem; color: #555;
    background: #14141a; border: 1px solid #2a2a35;
    padding: 4px 12px; border-radius: 100px; margin-right: 6px; margin-bottom: 6px;
}

div[data-testid="stFileUploader"] {
    background: transparent !important;
}
div[data-testid="stFileUploader"] label { color: #666 !important; font-size: 0.78rem !important; }
div[data-testid="stSelectbox"] > div > div {
    background: #0c0c0f !important; border: 1px solid #2a2a35 !important;
    border-radius: 10px !important; color: #e8e4dc !important;
}
div[data-testid="stSelectbox"] label {
    color: #666 !important; font-size: 0.78rem !important;
    text-transform: uppercase !important; letter-spacing: 0.1em !important;
}
div[data-testid="stTextInput"] input {
    background: #0c0c0f !important; border: 1px solid #2a2a35 !important;
    border-radius: 10px !important; color: #e8e4dc !important;
    font-family: 'DM Sans', sans-serif !important; padding: 0.7rem 1rem !important;
}
div[data-testid="stTextInput"] input:focus { border-color: #c9a96e !important; }
div[data-testid="stTextInput"] label {
    color: #666 !important; font-size: 0.78rem !important;
    text-transform: uppercase !important; letter-spacing: 0.1em !important;
}
div[data-testid="stButton"] button[kind="primary"] {
    background: #c9a96e !important; color: #0c0c0f !important;
    border: none !important; border-radius: 10px !important;
    font-family: 'DM Sans', sans-serif !important; font-size: 0.9rem !important;
    font-weight: 500 !important; padding: 0.6rem 2rem !important; width: 100% !important;
}
div[data-testid="stButton"] button[kind="secondary"] {
    background: transparent !important; color: #555 !important;
    border: 1px solid #2a2a35 !important; border-radius: 10px !important;
    font-family: 'DM Sans', sans-serif !important; font-size: 0.85rem !important;
    width: 100% !important;
}
div[data-testid="stButton"] button[kind="secondary"]:hover {
    border-color: #c9a96e55 !important; color: #c9a96e !important;
}
div[data-testid="stDownloadButton"] button {
    background: #14141a !important; color: #c9a96e !important;
    border: 1px solid #c9a96e44 !important; border-radius: 10px !important;
    font-family: 'DM Sans', sans-serif !important; font-size: 0.88rem !important;
    width: 100% !important;
}
div[data-testid="stExpander"] {
    background: #14141a !important; border: 1px solid #2a2a35 !important;
    border-radius: 14px !important; margin-bottom: 10px !important;
}
div[data-testid="stExpander"] summary { color: #e8e4dc !important; padding: 0.8rem 1rem !important; }
div[data-testid="stSpinner"] { color: #c9a96e !important; }
div[data-testid="stProgress"] > div > div { background: #c9a96e !important; }
div[data-testid="stProgress"] > div { background: #1e1e26 !important; border-radius: 99px !important; }
div[data-testid="stAlert"] {
    background: #1a0f0f !important; border: 1px solid #5c1f1f !important;
    border-radius: 10px !important; color: #e88 !important;
}
hr { border-color: #1e1e26 !important; }
</style>
""", unsafe_allow_html=True)

# ── Header ─────────────────────────────────────────────────────────
st.markdown("""
<div>
    <div class="page-badge">AI Feedback</div>
    <div class="page-title">Submit for <span>Review</span></div>
    <p class="page-sub">Upload your assignment, notes, or report — get detailed AI feedback instantly.</p>
</div>
""", unsafe_allow_html=True)

# ── Submission stats ───────────────────────────────────────────────
stats = get_submission_stats()
if stats["total"] > 0:
    s1, s2, s3 = st.columns(3)
    with s1:
        st.markdown(f'<div class="stat-card"><div class="stat-num">{stats["total"]}</div><div class="stat-label">Reviewed</div></div>', unsafe_allow_html=True)
    with s2:
        st.markdown(f'<div class="stat-card"><div class="stat-num">{stats["avg_score"]}%</div><div class="stat-label">Avg Score</div></div>', unsafe_allow_html=True)
    with s3:
        st.markdown(f'<div class="stat-card"><div class="stat-num">{stats["best_score"]}%</div><div class="stat-label">Best Score</div></div>', unsafe_allow_html=True)
    st.markdown("<br>", unsafe_allow_html=True)

# ── Upload form ────────────────────────────────────────────────────
st.markdown('<p class="section-label">Upload your work</p>', unsafe_allow_html=True)
st.markdown('<div class="upload-card">', unsafe_allow_html=True)

uploaded_file = st.file_uploader(
    "File",
    type        = ["txt", "md", "pdf", "png", "jpg", "jpeg"],
    label_visibility = "collapsed",
    help        = "Supported: .txt  .md  .pdf  .png  .jpg",
)

# Supported types info
st.markdown("""
<span class="info-chip">📄 .txt / .md</span>
<span class="info-chip">📑 .pdf (text-based)</span>
<span class="info-chip">🖼 .png / .jpg (handwritten)</span>
""", unsafe_allow_html=True)

st.markdown("</div>", unsafe_allow_html=True)

# ── Metadata ───────────────────────────────────────────────────────
st.markdown('<p class="section-label">Submission details</p>', unsafe_allow_html=True)

col1, col2 = st.columns(2)
with col1:
    subject_input = st.text_input(
        "Subject / Topic",
        placeholder = "e.g. Data Structures, OS, DBMS...",
    )
with col2:
    assignment_type = st.selectbox("Assignment Type", ASSIGNMENT_TYPES)

# Optional: link to a learning path
paths = get_all_paths()
path_options = {"None — standalone submission": None}
path_options.update({
    f"{p['topic'].title()}  ·  {p['level']}  ·  saved {p['created_at'][:10]}": p["id"]
    for p in paths
})
path_label   = st.selectbox("Link to Learning Path (optional)", list(path_options.keys()))
linked_path  = path_options[path_label]

# ── Submit button ──────────────────────────────────────────────────
st.markdown("<br>", unsafe_allow_html=True)
can_submit = bool(uploaded_file and subject_input and subject_input.strip())

if st.button("Submit for AI Review →", type="primary", disabled=not can_submit):
    if not can_submit:
        st.error("Please upload a file and enter the subject.")
    else:
        with st.spinner("Reading your file..."):
            try:
                file_bytes = uploaded_file.read()
                mime_type  = uploaded_file.type or "text/plain"
                content    = extract_text(file_bytes, mime_type, uploaded_file.name)
                wc         = word_count(content)
            except ValueError as e:
                st.error(str(e))
                st.stop()

        with st.spinner(f"AI is reviewing your {assignment_type.lower()} ({wc} words)..."):
            try:
                feedback = review_submission(
                    content         = content,
                    subject         = subject_input.strip(),
                    assignment_type = assignment_type,
                )
            except Exception as e:
                st.error(f"Review failed: {e}")
                st.stop()

        # Save to DB
        sub_id = save_submission(
            subject         = subject_input.strip(),
            assignment_type = assignment_type,
            file_name       = uploaded_file.name,
            file_type       = mime_type,
            score           = feedback.get("score", 0),
            grade           = feedback.get("grade", "-"),
            feedback_json   = json.dumps(feedback),
            path_id         = linked_path,
        )

        st.session_state["review_result"]    = feedback
        st.session_state["review_file_name"] = uploaded_file.name
        st.session_state["review_subject"]   = subject_input.strip()
        st.session_state["review_type"]      = assignment_type
        st.session_state["review_sub_id"]    = sub_id
        st.rerun()

if not can_submit and not uploaded_file:
    pass
elif not can_submit:
    st.markdown(
        '<p style="font-size:0.8rem;color:#c9a96e;text-align:center;margin-top:0.4rem">'
        'Enter the subject name to enable review.</p>',
        unsafe_allow_html=True,
    )

# ── Display results ────────────────────────────────────────────────
if st.session_state.get("review_result"):
    feedback    = st.session_state["review_result"]
    file_name   = st.session_state.get("review_file_name", "submission")
    subject_str = st.session_state.get("review_subject", "")
    asgn_type   = st.session_state.get("review_type", "Assignment")
    score       = feedback.get("score", 0)
    grade       = feedback.get("grade", "-")
    col_hex     = grade_colour(score)

    st.markdown("<hr>", unsafe_allow_html=True)

    # Score ring
    st.markdown(f"""
    <div class="score-wrap">
        <div class="score-big" style="color:{col_hex}">{score}%</div>
        <div style="font-size:1.1rem;color:#888;margin-top:4px">Grade {grade}</div>
        <div class="score-sub">{subject_str}  ·  {asgn_type}  ·  {file_name}</div>
    </div>
    """, unsafe_allow_html=True)
    st.progress(score / 100)
    st.markdown("<br>", unsafe_allow_html=True)

    # Summary
    st.markdown(f"""
    <div class="fb-card">
        <div class="fb-label">Overall Assessment</div>
        <div class="fb-text">{feedback.get("summary", "")}</div>
    </div>
    """, unsafe_allow_html=True)

    # Strengths + Improvements side by side
    col_s, col_i = st.columns(2)
    with col_s:
        st.markdown('<div class="fb-card">', unsafe_allow_html=True)
        st.markdown('<div class="fb-label">Strengths</div>', unsafe_allow_html=True)
        for s in feedback.get("strengths", []):
            st.markdown(f'<span class="tag green">+ {s}</span>', unsafe_allow_html=True)
        st.markdown('</div>', unsafe_allow_html=True)

    with col_i:
        st.markdown('<div class="fb-card">', unsafe_allow_html=True)
        st.markdown('<div class="fb-label">Areas to Improve</div>', unsafe_allow_html=True)
        for s in feedback.get("improvements", []):
            st.markdown(f'<span class="tag amber">^ {s}</span>', unsafe_allow_html=True)
        st.markdown('</div>', unsafe_allow_html=True)

    # Detailed feedback aspects
    detailed = feedback.get("detailed_feedback", [])
    if detailed:
        st.markdown('<p class="section-label">Detailed Feedback</p>', unsafe_allow_html=True)
        for item in detailed:
            st.markdown(f"""
            <div class="aspect-card">
                <div class="aspect-name">{item.get("aspect","")}</div>
                <div class="aspect-text">{item.get("comment","")}</div>
            </div>
            """, unsafe_allow_html=True)

    # Next steps
    next_steps = feedback.get("next_steps", [])
    if next_steps:
        st.markdown('<p class="section-label">Recommended Next Steps</p>', unsafe_allow_html=True)
        for i, step in enumerate(next_steps, 1):
            st.markdown(
                f'<p style="font-size:0.88rem;color:#b0aba0;padding:4px 0 4px 20px">'
                f'<span style="color:#c9a96e;font-weight:500">{i}.</span>  {step}</p>',
                unsafe_allow_html=True,
            )

    # PDF download
    st.markdown("<br>", unsafe_allow_html=True)
    dl_col, new_col = st.columns(2)

    with dl_col:
        try:
            pdf_bytes = generate_review_pdf(
                subject         = subject_str,
                assignment_type = asgn_type,
                file_name       = file_name,
                reviewed_at     = datetime.now().isoformat(),
                feedback        = feedback,
            )
            safe_name = subject_str.replace(" ", "_").lower()
            st.download_button(
                label     = "⬇ Download Feedback PDF",
                data      = pdf_bytes,
                file_name = f"review_{safe_name}.pdf",
                mime      = "application/pdf",
            )
        except Exception as e:
            st.error(f"PDF generation failed: {e}")

    with new_col:
        if st.button("Review Another File", type="secondary"):
            st.session_state.pop("review_result", None)
            st.session_state.pop("review_file_name", None)
            st.session_state.pop("review_subject", None)
            st.session_state.pop("review_type", None)
            st.rerun()

# ── Submission History ─────────────────────────────────────────────
history = get_submissions(limit=8)
if history:
    st.markdown("<br><hr>", unsafe_allow_html=True)
    with st.expander("📋 Recent submissions"):
        for h in history:
            col_h = grade_colour(h["score"] or 0)
            st.markdown(f"""
            <div class="hist-row">
                <div class="hist-score" style="color:{col_h}">{h["score"] or 0}%</div>
                <div class="hist-info">
                    <div class="hist-sub">{h["subject"]}  ·  {h["assignment_type"]}</div>
                    <div class="hist-meta">{h["file_name"]}  ·  {(h["reviewed_at"] or "")[:16]}</div>
                </div>
                <span style="font-size:0.7rem;color:#555;font-weight:500;
                             text-transform:uppercase;letter-spacing:0.1em">
                    {h["file_type"].split("/")[-1].upper()}
                </span>
            </div>
            """, unsafe_allow_html=True)

# ── Nav ────────────────────────────────────────────────────────────
st.markdown("<br><hr>", unsafe_allow_html=True)
n1, n2, n3 = st.columns(3)
with n1:
    if st.button("← Home", type="secondary"):
        st.switch_page("streamlit_app.py")
with n2:
    if st.button("📊 Progress", type="secondary"):
        st.switch_page("pages/1_Progress_Tracker.py")
with n3:
    if st.button("📝 Tasks", type="secondary"):
        st.switch_page("pages/2_Tasks.py")
