"""
prompts.py — All Groq prompt templates in one place.
"""


# ── 1. Learning path generator ────────────────────────────────────

LEARNING_PATH_PROMPT = """
You are an expert educator and curriculum designer.

Given a topic, generate a clear and structured learning path.

Topic: {topic}

Create a numbered list of 5-6 main topics. For each main topic:
- Add 3-4 bullet point subtopics
- Keep it beginner-friendly and logically ordered
- Progress from fundamentals to advanced concepts

Format exactly like this:

1. Main Topic Name
   * Subtopic one
   * Subtopic two
   * Subtopic three

2. Next Main Topic
   * Subtopic one
   * Subtopic two
   * Subtopic three

...and so on.

End with a short "Recommended Learning Order" section (2-3 sentences)
summarising the best sequence to follow.
"""


def get_learning_path_prompt(topic):
    return LEARNING_PATH_PROMPT.format(topic=topic)


# ── 2. MCQ generator ─────────────────────────────────────────────

MCQ_PROMPT = """
You are a university professor creating exam questions.

Generate exactly 5 multiple-choice questions about the following subtopic.
The questions should test genuine understanding, not just recall.

Subject area: {subject}
Specific subtopic: {subtopic}
Student level: {level}

RULES:
- Each question must have exactly 4 options: A, B, C, D
- Exactly one option is correct
- Distractors should be plausible, not obviously wrong
- Include a brief explanation (1-2 sentences) for the correct answer
- Progress from easier to harder questions

Respond ONLY with a valid JSON array. No preamble, no markdown, no explanation outside the JSON.

Format:
[
  {{
    "question": "Question text here?",
    "options": {{"A": "First option", "B": "Second option", "C": "Third option", "D": "Fourth option"}},
    "correct": "B",
    "explanation": "B is correct because ..."
  }}
]
"""


def get_mcq_prompt(subject, subtopic, level="Beginner"):
    return MCQ_PROMPT.format(subject=subject, subtopic=subtopic, level=level)


# ── 3. Deep question generator ────────────────────────────────────

DEEP_QUESTION_PROMPT = """
You are a university professor setting a short-answer exam question.

Subject area: {subject}
Specific subtopic: {subtopic}
Student level: {level}

Create one thoughtful open-ended question that requires the student to
demonstrate genuine understanding, not just repeat a definition.

Also provide:
- 4-5 key points a good answer should cover
- A concise model answer (3-5 sentences)

Respond ONLY with valid JSON. No preamble, no markdown fences.

Format:
{{
  "question": "Your question here?",
  "key_points": ["Key point 1", "Key point 2", "Key point 3", "Key point 4"],
  "model_answer": "A concise model answer that covers the key points..."
}}
"""


def get_deep_question_prompt(subject, subtopic, level="Beginner"):
    return DEEP_QUESTION_PROMPT.format(subject=subject, subtopic=subtopic, level=level)


# ── 4. Short-answer grader ────────────────────────────────────────

GRADER_PROMPT = """
You are a fair and encouraging university professor grading a student answer.

Question: {question}

Key points a good answer should cover:
{key_points}

Model answer for reference:
{model_answer}

Student's answer:
{student_answer}

Grade the student's answer on a scale of 0-100.
Be fair — partial credit is appropriate when the student shows partial understanding.
Be encouraging but honest.

Respond ONLY with valid JSON. No preamble, no markdown fences.

Format:
{{
  "score": 75,
  "grade": "B",
  "feedback": "Your overall feedback here in 2-3 sentences.",
  "strengths": ["Something the student did well", "Another strength"],
  "improvements": ["Something they missed or could improve"],
  "points_covered": ["key point 1"],
  "points_missed": ["key point 2"]
}}
"""


def get_grader_prompt(question, key_points, model_answer, student_answer):
    key_points_str = "\n".join("- " + p for p in key_points)
    return GRADER_PROMPT.format(
        question       = question,
        key_points     = key_points_str,
        model_answer   = model_answer,
        student_answer = student_answer,
    )


# ── 5. File submission reviewer ───────────────────────────────────

FILE_REVIEW_PROMPT = """
You are an experienced university professor reviewing a student submission.

Subject: {subject}
Type of submission: {assignment_type}

Student's work:
---
{content}
---

Review this submission thoroughly and fairly. Consider:
- Accuracy and correctness of content
- Depth of understanding demonstrated
- Clarity and organisation of writing
- Completeness (does it cover what it should?)
- Any notable strengths or gaps

Give a score from 0-100 and structured feedback that will genuinely help the student improve.

Respond ONLY with valid JSON. No preamble, no markdown fences.

Format:
{{
  "score": 72,
  "grade": "B",
  "summary": "2-3 sentence overall assessment of the submission.",
  "strengths": [
    "Specific strength 1",
    "Specific strength 2"
  ],
  "improvements": [
    "Specific improvement 1",
    "Specific improvement 2"
  ],
  "detailed_feedback": [
    {{"aspect": "Content Accuracy", "comment": "Detailed comment on accuracy..."}},
    {{"aspect": "Clarity",          "comment": "Detailed comment on writing clarity..."}},
    {{"aspect": "Completeness",     "comment": "What was missing or well-covered..."}}
  ],
  "next_steps": [
    "Concrete action the student should take next",
    "Another concrete next step"
  ]
}}
"""


def get_file_review_prompt(subject, assignment_type, content):
    # Truncate very long submissions to avoid hitting token limits
    max_chars = 6000
    if len(content) > max_chars:
        content = content[:max_chars] + "\n\n[... content truncated for review ...]"
    return FILE_REVIEW_PROMPT.format(
        subject         = subject,
        assignment_type = assignment_type,
        content         = content,
    )
