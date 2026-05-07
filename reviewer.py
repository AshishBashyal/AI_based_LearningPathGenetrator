"""
reviewer.py — File extraction + AI review logic.

Supports:
  .txt / .md       — read directly
  .pdf             — extract text with pypdf
  .png / .jpg etc  — OCR via Groq vision (image -> base64 -> Groq)

Flow:
  extract_text(file_bytes, mime_type, file_name) -> str
  review_submission(content, subject, assignment_type) -> dict
"""

import base64
import io
import json
import os
import re

from dotenv import load_dotenv
from groq import Groq
import pypdf
from PIL import Image

from prompts import get_file_review_prompt

load_dotenv()


# ─────────────────────────────────────────────────────────────────
# Groq client
# ─────────────────────────────────────────────────────────────────

def _groq() -> Groq:
    api_key = os.getenv("GROQ_API_KEY", "")
    if not api_key:
        raise ValueError("GROQ_API_KEY not set in .env")
    return Groq(api_key=api_key)


# ─────────────────────────────────────────────────────────────────
# JSON extraction helper
# ─────────────────────────────────────────────────────────────────

def _extract_json(text: str):
    clean = re.sub(r"```(?:json)?", "", text).strip().rstrip("`").strip()
    try:
        return json.loads(clean)
    except json.JSONDecodeError:
        pass
    for pattern in (r"(\{.*\})", r"(\[.*\])"):
        m = re.search(pattern, clean, re.DOTALL)
        if m:
            try:
                return json.loads(m.group(1))
            except json.JSONDecodeError:
                pass
    raise ValueError(f"Could not parse JSON from reviewer:\n{text[:400]}")


# ─────────────────────────────────────────────────────────────────
# Text extraction
# ─────────────────────────────────────────────────────────────────

def _extract_text_from_txt(file_bytes: bytes) -> str:
    """Decode plain text or markdown file."""
    for enc in ("utf-8", "latin-1", "cp1252"):
        try:
            return file_bytes.decode(enc).strip()
        except UnicodeDecodeError:
            continue
    return file_bytes.decode("utf-8", errors="replace").strip()


def _extract_text_from_pdf(file_bytes: bytes) -> str:
    """
    Extract all text from a PDF using pypdf.
    Raises ValueError if no text found (scanned PDF).
    """
    reader = pypdf.PdfReader(io.BytesIO(file_bytes))
    pages  = []
    for page in reader.pages:
        text = page.extract_text()
        if text:
            pages.append(text.strip())
    if not pages:
        raise ValueError(
            "Could not extract text from this PDF. "
            "It may be a scanned image — upload a .jpg or .png of the page instead."
        )
    return "\n\n".join(pages)


def _extract_text_from_image(file_bytes: bytes, mime_type: str) -> str:
    """
    Send image to Groq vision model and get a full text transcription.
    Resizes large images first to stay within token limits.
    """
    img = Image.open(io.BytesIO(file_bytes))
    max_dim = 1536
    if max(img.size) > max_dim:
        img.thumbnail((max_dim, max_dim), Image.LANCZOS)
        buf = io.BytesIO()
        fmt = "JPEG" if mime_type in ("image/jpeg", "image/jpg") else "PNG"
        img.save(buf, format=fmt)
        file_bytes = buf.getvalue()

    b64    = base64.standard_b64encode(file_bytes).decode()
    client = _groq()
    response = client.chat.completions.create(
        model="llama-3.2-11b-vision-preview",
        messages=[
            {
                "role": "user",
                "content": [
                    {
                        "type": "image_url",
                        "image_url": {"url": f"data:{mime_type};base64,{b64}"},
                    },
                    {
                        "type": "text",
                        "text": (
                            "Transcribe ALL text visible in this image exactly as written. "
                            "Include headings, body text, bullet points, diagram labels, "
                            "and any handwritten text. Preserve structure. "
                            "Output only the transcribed text — no commentary."
                        ),
                    },
                ],
            }
        ],
        max_tokens=2000,
    )
    transcribed = response.choices[0].message.content.strip()
    if not transcribed:
        raise ValueError("No text could be extracted from the image.")
    return f"[Transcribed from image: {mime_type}]\n\n{transcribed}"


def extract_text(file_bytes: bytes, mime_type: str, file_name: str) -> str:
    """Route to the correct extractor based on file extension/mime type."""
    ext = file_name.rsplit(".", 1)[-1].lower() if "." in file_name else ""

    if ext in ("txt", "md", "py", "csv") or mime_type in ("text/plain", "text/markdown"):
        return _extract_text_from_txt(file_bytes)

    if ext == "pdf" or mime_type == "application/pdf":
        return _extract_text_from_pdf(file_bytes)

    if ext in ("png", "jpg", "jpeg", "webp", "gif", "bmp") or mime_type.startswith("image/"):
        return _extract_text_from_image(file_bytes, mime_type)

    # Fallback: try plain text
    try:
        return _extract_text_from_txt(file_bytes)
    except Exception:
        raise ValueError(
            f"Unsupported file type '.{ext}'. "
            "Please upload a .txt, .pdf, .png, or .jpg file."
        )


# ─────────────────────────────────────────────────────────────────
# AI review
# ─────────────────────────────────────────────────────────────────

def review_submission(content: str, subject: str, assignment_type: str) -> dict:
    """
    Send extracted text to Groq for academic review.

    Returns dict with keys:
      score, grade, summary, strengths, improvements,
      detailed_feedback [{aspect, comment}], next_steps
    """
    if not content or not content.strip():
        raise ValueError("No content to review.")

    prompt   = get_file_review_prompt(subject, assignment_type, content)
    client   = _groq()
    response = client.chat.completions.create(
        model="llama-3.1-8b-instant",
        messages=[{"role": "user", "content": prompt}],
        max_tokens=1500,
    )
    raw  = response.choices[0].message.content.strip()
    data = _extract_json(raw)

    if "grade" not in data and "score" in data:
        s = int(data["score"])
        data["grade"] = (
            "A" if s >= 90 else
            "B" if s >= 75 else
            "C" if s >= 60 else
            "D" if s >= 45 else "F"
        )

    return data


# ─────────────────────────────────────────────────────────────────
# Utilities
# ─────────────────────────────────────────────────────────────────

def word_count(text: str) -> int:
    return len(text.split())


SUPPORTED_EXTENSIONS = ["txt", "md", "pdf", "png", "jpg", "jpeg"]

ASSIGNMENT_TYPES = [
    "Assignment",
    "Lab Report",
    "Essay",
    "Notes / Summary",
    "Code Submission",
    "Research Paper",
    "Case Study",
    "Project Report",
]
