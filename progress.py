"""
progress.py — Learning path parsing and progress computation.

FIX: Parser rewritten to be robust against all LLaMA 3.1 output formats.
"""

import re
from typing import TypedDict


# ──────────────────────────────────────────────────────────────────
# Types
# ──────────────────────────────────────────────────────────────────

class Subtopic(TypedDict):
    idx:   int
    title: str


class MainTopic(TypedDict):
    idx:       int
    title:     str
    subtopics: list[Subtopic]


# ──────────────────────────────────────────────────────────────────
# Parser internals
# ──────────────────────────────────────────────────────────────────

def _clean(text: str) -> str:
    """
    Strip ALL markdown decoration before parsing.

    WHY: LLaMA 3.1 freely mixes bold (**), italic (*), code fences (```),
    and headings (###) even when the prompt says not to. Stripping them
    first keeps every downstream regex simple — it only ever sees plain text.

    Order matters:
      1. Fenced code blocks first (multi-line, must come before inline code)
      2. Inline code / bold / italic
      3. ATX headings (## Title)
    """
    # 1. Fenced code blocks  ```...```
    text = re.sub(r"```[\s\S]*?```", "", text)

    # 2. Bold-italic  ***text***  and bold  **text**
    text = re.sub(r"\*{2,3}(.+?)\*{2,3}", r"\1", text)

    # 3. Inline code  `text`
    text = re.sub(r"`(.+?)`", r"\1", text)

    # 4. ATX headings  ### text  (strip the hashes only, keep the text)
    text = re.sub(r"^#{1,6}\s*", "", text, flags=re.MULTILINE)

    return text


# Lines that are preamble / filler text emitted before the actual list.
# WHY: LLaMA often opens with "Here is your learning path for …" or
# "Sure! Here's a structured curriculum for …".  Detecting and skipping
# these avoids treating them as subtopics.
_PREAMBLE_RE = re.compile(
    r"^\s*("
    r"here\s+is|here's|sure[,!]?|of\s+course|below\s+is|"
    r"certainly|absolutely|great[,!]?|i('ve| have)\s+created|"
    r"the\s+following|this\s+is|as\s+requested|recommended\s+learning"
    r")",
    re.IGNORECASE,
)

# Numbered main topics:  "1. Title"  "1) Title"  "1: Title"  "1 - Title"
_MAIN_RE = re.compile(r"^\s*(\d+)\s*[.):\-]\s+(.+)$", re.MULTILINE)

# Bullet subtopics — all common bullet characters, with optional leading spaces
_SUB_RE = re.compile(r"^[ \t]*[*\-–—•◦▸►+]\s+(.+)$", re.MULTILINE)

# "Recommended Learning Order" trailing section — strip it before parsing
# WHY: it contains numbered sentences that would be mis-detected as main topics
_TRAILING_RE = re.compile(
    r"(recommended\s+learning\s+order|learning\s+order|summary|conclusion).*$",
    re.IGNORECASE | re.DOTALL,
)


def parse_learning_path(path_text: str) -> list[MainTopic]:
    """
    Parse AI-generated text into a structured list of MainTopic dicts.

    Handles every format LLaMA 3.1 produces in practice:
      • Plain:          1. Title / * subtopic
      • Bold numbers:   **1. Title** / * subtopic
      • Bold bullets:   1. Title / * **subtopic**
      • Hash headings:  ### 1. Title / * subtopic
      • Dash bullets:   - subtopic
      • Em-dash bullets: – subtopic
      • Preamble prose  ("Here is your learning path …")
      • Trailing recap  ("Recommended Learning Order …")
      • Mixed any of the above

    Returns [] only if the text truly contains no numbered list with bullets.
    """
    if not path_text or not path_text.strip():
        return []

    # Guard: Groq error strings saved to DB (e.g. "[Groq error] ...")
    # These will never contain a valid numbered list — return early.
    if path_text.startswith("[Groq error]") or path_text.startswith("Error:"):
        return []

    # ── 1. Strip markdown ──────────────────────────────────────────
    text = _clean(path_text)

    # ── 2. Drop trailing "Recommended Learning Order" section ──────
    #   WHY: those numbered sentences would be mis-parsed as main topics.
    text = _TRAILING_RE.sub("", text)

    # ── 3. Find all numbered-topic anchors ─────────────────────────
    main_matches = list(_MAIN_RE.finditer(text))

    topics: list[MainTopic] = []

    for i, match in enumerate(main_matches):
        title = match.group(2).strip()

        # Skip obviously non-title lines (too short, or preamble-like)
        if len(title) < 3 or _PREAMBLE_RE.match(title):
            continue

        # ── 4. Slice the section belonging to this topic ───────────
        section_start = match.end()
        section_end   = (
            main_matches[i + 1].start()
            if i + 1 < len(main_matches)
            else len(text)
        )
        section = text[section_start:section_end]

        # ── 5. Extract bullet subtopics from that slice ────────────
        subtopics: list[Subtopic] = []
        for j, sub in enumerate(_SUB_RE.finditer(section)):
            sub_title = sub.group(1).strip()
            # Skip blank or preamble-like bullets
            if sub_title and not _PREAMBLE_RE.match(sub_title):
                subtopics.append({"idx": j, "title": sub_title})

        # ── 6. Only keep topics that have at least one subtopic ────
        #   WHY: avoids capturing the "Recommended Learning Order: 1."
        #   sentence fragments that survived trimming.
        if subtopics:
            topics.append({
                "idx":       len(topics),   # re-index so indices are always 0-based
                "title":     title,
                "subtopics": subtopics,
            })

    return topics


# ──────────────────────────────────────────────────────────────────
# Progress computation  (unchanged logic, kept here for co-location)
# ──────────────────────────────────────────────────────────────────

def overall_progress(
    topics: list[MainTopic],
    progress_db: dict,
) -> tuple[int, int, int]:
    """
    Returns (done_count, total_count, percentage_int) across all topics.
    """
    total = sum(len(t["subtopics"]) for t in topics)
    done  = sum(
        1
        for t in topics
        for s in t["subtopics"]
        if progress_db.get((t["idx"], s["idx"]), {}).get("is_done", 0)
    )
    pct = round(done / total * 100) if total else 0
    return done, total, pct


def topic_progress(
    topic: MainTopic,
    progress_db: dict,
) -> tuple[int, int, int]:
    """
    Returns (done_count, total_count, percentage_int) for one topic.
    """
    total = len(topic["subtopics"])
    done  = sum(
        1
        for s in topic["subtopics"]
        if progress_db.get((topic["idx"], s["idx"]), {}).get("is_done", 0)
    )
    pct = round(done / total * 100) if total else 0
    return done, total, pct