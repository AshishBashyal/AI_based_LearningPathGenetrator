"""
tasks.py — Task generation and grading logic (MCQ + short answer).
This is the logic module — NOT a page file.
Imported by pages/2_Tasks.py.
"""

import json
import re
import os
from groq import Groq
from dotenv import load_dotenv
from prompts import get_mcq_prompt, get_deep_question_prompt, get_grader_prompt

load_dotenv()


# ── Groq client ────────────────────────────────────────────────────

def _groq() -> Groq:
    api_key = os.getenv("GROQ_API_KEY", "")
    if not api_key:
        raise ValueError("GROQ_API_KEY not set in .env")
    return Groq(api_key=api_key)


def _call(prompt: str, max_tokens: int = 1500) -> str:
    client = _groq()
    response = client.chat.completions.create(
        model="llama-3.1-8b-instant",
        messages=[{"role": "user", "content": prompt}],
        max_tokens=max_tokens,
    )
    return response.choices[0].message.content.strip()


# ── JSON extraction ────────────────────────────────────────────────

def _extract_json(text: str):
    """
    Robustly parse JSON out of a model response.
    Handles pure JSON, ```json fences, and embedded JSON inside prose.
    """
    clean = re.sub(r"```(?:json)?", "", text).strip().rstrip("`").strip()

    try:
        return json.loads(clean)
    except json.JSONDecodeError:
        pass

    for pattern in (r"(\[.*\])", r"(\{.*\})"):
        m = re.search(pattern, clean, re.DOTALL)
        if m:
            try:
                return json.loads(m.group(1))
            except json.JSONDecodeError:
                pass

    raise ValueError(f"Could not parse JSON from model response:\n{text[:500]}")


# ── MCQ generation ─────────────────────────────────────────────────

def generate_mcqs(subject: str, subtopic: str, level: str = "Beginner") -> list[dict]:
    """
    Generate 5 MCQs for a subtopic.
    Returns list of {question, options, correct, explanation}.
    """
    prompt = get_mcq_prompt(subject, subtopic, level)
    raw    = _call(prompt, max_tokens=2000)
    data   = _extract_json(raw)

    if not isinstance(data, list):
        raise ValueError("MCQ response is not a JSON array.")

    validated = []
    for i, q in enumerate(data):
        if not all(k in q for k in ("question", "options", "correct", "explanation")):
            raise ValueError(f"MCQ item {i} missing required fields.")
        if q["correct"] not in q["options"]:
            raise ValueError(f"MCQ item {i} has invalid 'correct' key: {q['correct']}")
        validated.append(q)

    return validated


# ── MCQ grading ────────────────────────────────────────────────────

def grade_mcqs(questions: list[dict], answers: dict[int, str]) -> dict:
    """
    Grade a completed MCQ session. No AI needed — pure Python.

    Args:
        questions: list from generate_mcqs()
        answers:   {question_index: chosen_letter}  e.g. {0: "B", 1: "A"}

    Returns:
        {score, correct, total, results: [{question, options, chosen,
                                           correct, is_correct, explanation}]}
    """
    total   = len(questions)
    correct = 0
    results = []

    for i, q in enumerate(questions):
        chosen     = answers.get(i)
        is_correct = chosen == q["correct"]
        if is_correct:
            correct += 1
        results.append({
            "question":    q["question"],
            "options":     q["options"],
            "chosen":      chosen,
            "correct":     q["correct"],
            "is_correct":  is_correct,
            "explanation": q["explanation"],
        })

    score = round(correct / total * 100) if total else 0
    return {"score": score, "correct": correct, "total": total, "results": results}


# ── Deep question (short answer) generation ────────────────────────

def generate_deep_question(subject: str, subtopic: str, level: str = "Beginner") -> dict:
    """
    Generate one open-ended question.
    Returns {question, key_points, model_answer}.
    """
    prompt = get_deep_question_prompt(subject, subtopic, level)
    raw    = _call(prompt, max_tokens=800)
    data   = _extract_json(raw)

    if not isinstance(data, dict):
        raise ValueError("Deep question response is not a JSON object.")
    for key in ("question", "key_points", "model_answer"):
        if key not in data:
            raise ValueError(f"Deep question missing field: {key}")

    return data


# ── Short-answer grading ───────────────────────────────────────────

def grade_short_answer(question: dict, student_answer: str) -> dict:
    """
    Use Groq to grade a student's written response.
    Returns {score, grade, feedback, strengths, improvements,
             points_covered, points_missed}.
    """
    if not student_answer or not student_answer.strip():
        return {
            "score": 0, "grade": "F",
            "feedback": "No answer was submitted.",
            "strengths": [], "improvements": ["Please write an answer."],
            "points_covered": [], "points_missed": question.get("key_points", []),
        }

    prompt = get_grader_prompt(
        question       = question["question"],
        key_points     = question["key_points"],
        model_answer   = question["model_answer"],
        student_answer = student_answer.strip(),
    )
    raw  = _call(prompt, max_tokens=800)
    data = _extract_json(raw)

    if "grade" not in data and "score" in data:
        data["grade"] = score_to_grade(data["score"])

    return data


# ── Helpers ────────────────────────────────────────────────────────

def score_to_grade(score: int) -> str:
    if score >= 90: return "A"
    if score >= 75: return "B"
    if score >= 60: return "C"
    if score >= 45: return "D"
    return "F"


def grade_colour(score: int) -> str:
    """CSS hex colour matching score band."""
    if score >= 80: return "#4caf82"
    if score >= 60: return "#c9a96e"
    if score >= 40: return "#e07b39"
    return "#c0504d"
