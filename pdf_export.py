"""
pdf_export.py — PDF report generation using fpdf2

  generate_progress_pdf()  — learning path + completion status
  generate_review_pdf()    — AI feedback report for a submission

Both return raw bytes for st.download_button().
"""

from fpdf import FPDF
from datetime import date


GOLD  = (201, 169, 110)
WHITE = (240, 235, 224)
DARK  = (20,  20,  26)
GREY  = (100, 95,  88)
GREEN = (76,  175, 130)
RED   = (192, 80,  77)
AMBER = (201, 169, 110)


def _base_pdf():
    pdf = FPDF()
    pdf.set_auto_page_break(auto=True, margin=20)
    pdf.set_margins(20, 20, 20)
    return pdf


def _header_band(pdf, title, subtitle):
    pdf.set_fill_color(*DARK)
    pdf.rect(0, 0, 210, 42, "F")
    pdf.set_fill_color(*GOLD)
    pdf.rect(0, 40, 210, 2, "F")
    pdf.set_text_color(*GOLD)
    pdf.set_font("Helvetica", "B", 18)
    pdf.set_xy(20, 10)
    pdf.cell(170, 10, title, ln=True)
    pdf.set_text_color(*GREY)
    pdf.set_font("Helvetica", "", 9)
    pdf.set_xy(20, 22)
    pdf.cell(170, 6, subtitle, ln=True)
    pdf.set_font("Helvetica", "", 8)
    pdf.set_xy(20, 30)
    pdf.cell(170, 6, "Generated " + date.today().strftime("%d %B %Y"), ln=True)
    pdf.set_y(52)


def _section_label(pdf, text):
    pdf.set_font("Helvetica", "B", 7)
    pdf.set_text_color(*GOLD)
    pdf.set_x(20)
    pdf.cell(0, 6, text.upper(), ln=True)
    pdf.ln(1)


def _divider(pdf):
    pdf.set_draw_color(*DARK)
    pdf.set_line_width(0.3)
    pdf.line(20, pdf.get_y(), 190, pdf.get_y())
    pdf.ln(4)


def _stat_row(pdf, label, value, value_color=None):
    if value_color is None:
        value_color = GOLD
    pdf.set_font("Helvetica", "", 9)
    pdf.set_text_color(*GREY)
    pdf.set_x(20)
    pdf.cell(60, 7, label)
    pdf.set_font("Helvetica", "B", 9)
    pdf.set_text_color(*value_color)
    pdf.cell(0, 7, value, ln=True)


def _bullet(pdf, text, color=None, indent=26):
    if color is None:
        color = WHITE
    pdf.set_font("Helvetica", "", 9)
    pdf.set_text_color(*color)
    pdf.set_x(indent)
    pdf.cell(5, 6, "-")
    pdf.set_x(indent + 5)
    pdf.multi_cell(0, 6, text, ln=True)


def _score_box(pdf, score, grade):
    color = GREEN if score >= 75 else (AMBER if score >= 50 else RED)
    x, y = 140, 52
    pdf.set_fill_color(*color)
    pdf.rect(x, y, 50, 28, "F")
    pdf.set_text_color(255, 255, 255)
    pdf.set_font("Helvetica", "B", 22)
    pdf.set_xy(x, y + 2)
    pdf.cell(50, 12, str(score) + "%", align="C", ln=True)
    pdf.set_font("Helvetica", "B", 11)
    pdf.set_xy(x, y + 14)
    pdf.cell(50, 10, "Grade  " + str(grade), align="C", ln=True)
    pdf.set_text_color(*WHITE)


# ── 1. Progress Report ────────────────────────────────────────────

def generate_progress_pdf(
    topic, level, duration, created_at,
    topics, progress_db,
    streak, total_study_days, done, total, pct,
):
    from progress import topic_progress

    pdf = _base_pdf()
    pdf.add_page()

    _header_band(
        pdf,
        title    = "Learning Path - " + topic.title(),
        subtitle = level + "  -  " + duration + "  -  Started " + created_at[:10],
    )

    _section_label(pdf, "Overview")
    _stat_row(pdf, "Overall completion", str(pct) + "%  (" + str(done) + "/" + str(total) + " subtopics)")
    _stat_row(pdf, "Current streak",     str(streak) + (" days" if streak != 1 else " day"))
    _stat_row(pdf, "Total study days",   str(total_study_days))
    _stat_row(pdf, "Level",              level)
    _stat_row(pdf, "Duration plan",      duration)
    pdf.ln(4)
    _divider(pdf)

    _section_label(pdf, "Topic Breakdown")

    for t in topics:
        t_done, t_total, t_pct = topic_progress(t, progress_db)
        is_complete = (t_pct == 100)

        pdf.set_font("Helvetica", "B", 10)
        pdf.set_text_color(*WHITE)
        pdf.set_x(20)
        status_mark = "DONE" if is_complete else (str(t_pct) + "%")
        pdf.cell(155, 8, str(t["idx"]+1) + ". " + t["title"], ln=False)

        badge_color = GREEN if is_complete else (AMBER if t_pct > 0 else GREY)
        pdf.set_text_color(*badge_color)
        pdf.set_font("Helvetica", "B", 8)
        pdf.cell(0, 8, status_mark, ln=True)

        for s in t["subtopics"]:
            key     = (t["idx"], s["idx"])
            is_done = bool(progress_db.get(key, {}).get("is_done", 0))
            color   = GREEN if is_done else GREY
            prefix  = "[x]" if is_done else "[ ]"
            pdf.set_font("Helvetica", "", 8)
            pdf.set_text_color(*color)
            pdf.set_x(28)
            pdf.cell(8, 6, prefix)
            pdf.set_x(36)
            pdf.multi_cell(0, 6, s["title"], ln=True)

        pdf.ln(2)

    pdf.set_y(-20)
    pdf.set_font("Helvetica", "", 7)
    pdf.set_text_color(*GREY)
    pdf.cell(0, 6, "AI Learning Path Generator  -  Progress Report", align="C")

    return bytes(pdf.output())


# ── 2. Submission Review Report ───────────────────────────────────

def generate_review_pdf(
    subject, assignment_type, file_name, reviewed_at, feedback,
):
    score = feedback.get("score", 0)
    grade = feedback.get("grade", "-")

    pdf = _base_pdf()
    pdf.add_page()

    _header_band(
        pdf,
        title    = "Review Report - " + subject,
        subtitle = assignment_type + "  -  " + file_name + "  -  " + (reviewed_at[:16] if reviewed_at else ""),
    )
    _score_box(pdf, score, grade)

    _section_label(pdf, "Overall Assessment")
    pdf.set_font("Helvetica", "", 9)
    pdf.set_text_color(*WHITE)
    pdf.set_x(20)
    pdf.multi_cell(110, 6, feedback.get("summary", ""), ln=True)
    pdf.ln(3)
    _divider(pdf)

    strengths = feedback.get("strengths", [])
    if strengths:
        _section_label(pdf, "Strengths")
        for s in strengths:
            _bullet(pdf, s, color=GREEN)
        pdf.ln(2)

    improvements = feedback.get("improvements", [])
    if improvements:
        _section_label(pdf, "Areas for Improvement")
        for s in improvements:
            _bullet(pdf, s, color=AMBER)
        pdf.ln(2)

    _divider(pdf)

    detailed = feedback.get("detailed_feedback", [])
    if detailed:
        _section_label(pdf, "Detailed Feedback")
        for item in detailed:
            aspect  = item.get("aspect", "")
            comment = item.get("comment", "")
            pdf.set_font("Helvetica", "B", 9)
            pdf.set_text_color(*GOLD)
            pdf.set_x(20)
            pdf.cell(0, 7, aspect, ln=True)
            pdf.set_font("Helvetica", "", 8)
            pdf.set_text_color(*WHITE)
            pdf.set_x(26)
            pdf.multi_cell(164, 5, comment, ln=True)
            pdf.ln(2)

    next_steps = feedback.get("next_steps", [])
    if next_steps:
        _divider(pdf)
        _section_label(pdf, "Recommended Next Steps")
        for i, step in enumerate(next_steps, 1):
            pdf.set_font("Helvetica", "B", 8)
            pdf.set_text_color(*GOLD)
            pdf.set_x(20)
            pdf.cell(8, 6, str(i) + ".")
            pdf.set_font("Helvetica", "", 8)
            pdf.set_text_color(*WHITE)
            pdf.multi_cell(0, 6, step, ln=True)
        pdf.ln(2)

    pdf.set_y(-20)
    pdf.set_font("Helvetica", "", 7)
    pdf.set_text_color(*GREY)
    pdf.cell(0, 6, "AI Learning Path Generator  -  Submission Review Report", align="C")

    return bytes(pdf.output())
