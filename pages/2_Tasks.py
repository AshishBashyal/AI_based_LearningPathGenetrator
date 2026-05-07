"""
pages/2_Tasks.py — MCQ quiz + AI-graded open-ended questions.
"""

import json
import streamlit as st
from layout import render_sidebar, PAGES
from database import (
    init_db, get_path_by_id, get_quiz_history, get_quiz_stats,
    create_quiz_session, complete_quiz_session,
)
from progress import parse_learning_path
from tasks import (
    generate_mcqs, grade_mcqs,
    generate_deep_question, grade_short_answer,
    score_to_grade, grade_colour,
)

# ── Config ─────────────────────────────────────────────────────────
st.set_page_config(page_title="Tasks", page_icon="✅", layout="wide")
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

.score-badge {
    display: inline-block; font-size: 2.5rem; font-weight: 700;
    font-family: 'Playfair Display', serif; padding: 0.5rem 1.5rem;
    border-radius: 12px; background: #14141a; border: 2px solid;
}
.q-card {
    background: #14141a; border: 1px solid #2a2a35; border-radius: 12px;
    padding: 1.25rem 1.5rem; margin-bottom: 1rem;
}
.correct   { border-color: #4caf82 !important; }
.incorrect { border-color: #c0504d !important; }
.page-title {
    font-family: 'Playfair Display', serif; font-size: 2rem;
    font-weight: 700; color: #f0ebe0; margin-bottom: 0.25rem;
}
</style>
""", unsafe_allow_html=True)

# ── Guard ──────────────────────────────────────────────────────────
path_id = st.session_state.get("selected_path_id")
if not path_id:
    st.warning("No learning path selected.")
    if st.button("← Go to Home"):
        st.switch_page(PAGES["🏠 Home"])
    st.stop()

path = get_path_by_id(path_id)
if not path:
    st.error("Path not found.")
    st.stop()

topics = parse_learning_path(path["path_text"])
if not topics:
    st.error("Could not parse the learning path. Try regenerating it.")
    st.stop()

level = path.get("level", "Beginner")

# ── Page header ────────────────────────────────────────────────────
st.markdown('<div class="page-title">✅ Tasks</div>', unsafe_allow_html=True)
st.caption(f"{path['topic']} · {level}")

# ── Topic + subtopic selectors ─────────────────────────────────────
topic_labels = [t["title"] for t in topics]
selected_topic_title = st.selectbox("Main Topic", topic_labels, key="task_topic_sel")
selected_topic = next(t for t in topics if t["title"] == selected_topic_title)

sub_labels = [s["title"] for s in selected_topic["subtopics"]]
selected_sub_title = st.selectbox("Subtopic", sub_labels, key="task_sub_sel")
selected_sub = next(s for s in selected_topic["subtopics"] if s["title"] == selected_sub_title)

task_type = st.radio("Task type", ["MCQ Quiz", "Short Answer"], horizontal=True, key="task_type_radio")

# ── Session state for active quiz ──────────────────────────────────
quiz_key   = f"quiz_{path_id}_{selected_topic['idx']}_{selected_sub['idx']}_{task_type}"
result_key = f"result_{quiz_key}"

if quiz_key not in st.session_state:
    st.session_state[quiz_key]   = None
if result_key not in st.session_state:
    st.session_state[result_key] = None

# ── Generate button ────────────────────────────────────────────────
if st.button("Generate Task →", type="primary", key="gen_task_btn"):
    with st.spinner("Generating…"):
        try:
            if task_type == "MCQ Quiz":
                questions  = generate_mcqs(path["topic"], selected_sub_title, level)
                session_id = create_quiz_session(
                    path_id        = path_id,
                    main_topic_idx = selected_topic["idx"],
                    subtopic_idx   = selected_sub["idx"],
                    subtopic_name  = selected_sub_title,
                    task_type      = "mcq",
                    subject        = path["topic"],
                    questions_json = json.dumps(questions),
                )
                st.session_state[quiz_key]   = {"questions": questions, "session_id": session_id}
                st.session_state[result_key] = None

            else:  # Short Answer
                question   = generate_deep_question(path["topic"], selected_sub_title, level)
                session_id = create_quiz_session(
                    path_id        = path_id,
                    main_topic_idx = selected_topic["idx"],
                    subtopic_idx   = selected_sub["idx"],
                    subtopic_name  = selected_sub_title,
                    task_type      = "short_answer",
                    subject        = path["topic"],
                    questions_json = json.dumps(question),
                )
                st.session_state[quiz_key]   = {"question": question, "session_id": session_id}
                st.session_state[result_key] = None

        except Exception as e:
            st.error(f"Generation failed: {e}")

# ── Render active MCQ ──────────────────────────────────────────────
quiz_state   = st.session_state.get(quiz_key)
result_state = st.session_state.get(result_key)

if quiz_state and task_type == "MCQ Quiz":
    questions  = quiz_state["questions"]
    session_id = quiz_state["session_id"]

    if result_state is None:
        st.markdown("---")
        answers: dict[int, str] = {}
        for i, q in enumerate(questions):
            opts   = [f"{k}: {v}" for k, v in q["options"].items()]
            st.markdown(f"**Q{i+1}. {q['question']}**")
            choice = st.radio("", opts, key=f"mcq_q{i}_{quiz_key}", label_visibility="collapsed")
            if choice:
                answers[i] = choice[0]   # extract letter "A", "B", etc.

        if st.button("Submit Answers", type="primary", key=f"submit_mcq_{quiz_key}"):
            result        = grade_mcqs(questions, answers)
            feedback_json = json.dumps(result["results"])
            complete_quiz_session(
                session_id    = session_id,
                answers_json  = json.dumps(answers),
                score         = result["score"],
                feedback_json = feedback_json,
                path_id       = path_id,
            )
            st.session_state[result_key] = result
            st.rerun()

    else:
        r      = result_state
        colour = grade_colour(r["score"])
        grade  = score_to_grade(r["score"])
        st.markdown(f"""
        <div class="score-badge" style="border-color:{colour};color:{colour}">
            {grade} · {r['score']}%
        </div>
        <p style="color:#888;margin-top:.5rem">{r['correct']}/{r['total']} correct</p>
        """, unsafe_allow_html=True)

        for i, res in enumerate(r["results"]):
            cls  = "correct" if res["is_correct"] else "incorrect"
            icon = "✅" if res["is_correct"] else "❌"
            st.markdown(f"""
            <div class="q-card {cls}">
                <b>Q{i+1}. {res['question']}</b><br>
                {icon} Your answer: <b>{res['chosen']}</b> &nbsp;|&nbsp;
                Correct: <b>{res['correct']}</b><br>
                <small style="color:#888">{res['explanation']}</small>
            </div>
            """, unsafe_allow_html=True)

        if st.button("Try Again", key=f"retry_mcq_{quiz_key}"):
            st.session_state[quiz_key]   = None
            st.session_state[result_key] = None
            st.rerun()

# ── Render active Short Answer ─────────────────────────────────────
elif quiz_state and task_type == "Short Answer":
    question   = quiz_state["question"]
    session_id = quiz_state["session_id"]

    st.markdown("---")
    st.markdown(f"**{question['question']}**")

    if result_state is None:
        answer = st.text_area("Your answer", height=160, key=f"sa_ans_{quiz_key}")

        if st.button("Submit for Grading", type="primary", key=f"submit_sa_{quiz_key}"):
            if not answer.strip():
                st.warning("Please write an answer before submitting.")
            else:
                with st.spinner("Grading…"):
                    result = grade_short_answer(question, answer)
                complete_quiz_session(
                    session_id    = session_id,
                    answers_json  = json.dumps({"answer": answer}),
                    score         = result["score"],
                    feedback_json = json.dumps(result),
                    path_id       = path_id,
                )
                st.session_state[result_key] = result
                st.rerun()
    else:
        r      = result_state
        colour = grade_colour(r["score"])
        grade  = score_to_grade(r["score"])
        st.markdown(f"""
        <div class="score-badge" style="border-color:{colour};color:{colour}">
            {grade} · {r['score']}%
        </div>
        """, unsafe_allow_html=True)
        st.markdown(f"> {r.get('feedback', '')}")

        c1, c2 = st.columns(2)
        with c1:
            st.markdown("**✅ Strengths**")
            for s in r.get("strengths", []):
                st.markdown(f"- {s}")
        with c2:
            st.markdown("**📈 Improvements**")
            for s in r.get("improvements", []):
                st.markdown(f"- {s}")

        if st.button("Try Again", key=f"retry_sa_{quiz_key}"):
            st.session_state[quiz_key]   = None
            st.session_state[result_key] = None
            st.rerun()

# ── Quiz history ───────────────────────────────────────────────────
st.markdown("---")
with st.expander("📜 Recent Quiz History"):
    history = get_quiz_history(path_id)
    if not history:
        st.caption("No completed quizzes yet.")
    else:
        stats = get_quiz_stats(path_id)
        sc1, sc2, sc3 = st.columns(3)
        sc1.metric("Total Attempts", stats["total"])
        sc2.metric("Avg Score",      f"{stats['avg_score']}%")
        sc3.metric("Best Score",     f"{stats['best_score']}%")
        st.markdown("---")
        for h in history:
            colour = grade_colour(h["score"] or 0)
            st.markdown(
                f"**{h['subtopic_name']}** &nbsp; `{h['task_type']}` &nbsp; "
                f"<span style='color:{colour}'>{h['score']}%</span> &nbsp; "
                f"<small style='color:#666'>{(h['completed_at'] or '')[:16]}</small>",
                unsafe_allow_html=True,
            )

# ── Bottom nav ─────────────────────────────────────────────────────
st.markdown("---")
b1, b2 = st.columns(2)
with b1:
    if st.button("← Progress", use_container_width=True):
        st.switch_page(PAGES["📊 Progress Tracker"])
with b2:
    if st.button("Review →", use_container_width=True):
        st.switch_page(PAGES["🔍 Review"])
