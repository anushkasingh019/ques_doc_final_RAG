"""Structured question-number extraction from page-aware PDF text."""

from dataclasses import dataclass
import re
from typing import List, Optional

from app.services.pdf_service import ExtractedPage


@dataclass(frozen=True)
class ExtractedQuestion:
    """Structured representation of a numbered question found in a PDF."""

    question_number: int
    marker: str
    question_text: str
    page_number: int
    explicit_marker: bool
    surrounding_context: str


@dataclass(frozen=True)
class QuestionLookupResult:
    """Result of searching a document for a specific question number."""

    status: str  # found | ambiguous | not_found
    question_number: int
    selected: Optional[ExtractedQuestion] = None
    candidates: List[ExtractedQuestion] = None  # type: ignore[assignment]

    def __post_init__(self) -> None:
        if self.candidates is None:
            object.__setattr__(self, "candidates", [])


# Explicit question prefixes: Q1., Q.1., Q1), Q.1), Question 1, Question No. 1, Ques. 1, Q. No. 1
_EXPLICIT_MARKER_RE = re.compile(
    r"^\s*(?P<marker>"
    r"(?:Q(?:uestion)?\.?\s*(?:No\.?|Number)?\s*\.?\s*|Ques\.?\s*)"
    r"(?P<num>\d{1,4})"
    r"(?:\s*[.):\-])?"
    r")\s*(?P<rest>.*)$",
    re.IGNORECASE,
)

# Plain numeric prefixes: 1., 1), 1: (must not be followed by another digit like 1.5 or 1.2.3)
_PLAIN_MARKER_RE = re.compile(
    r"^\s*(?P<marker>(?P<num>\d{1,3})\s*[.):](?!\d))\s*(?P<rest>.*)$"
)

# Boundary markers where a question clearly ends
_ANSWER_OR_SECTION_RE = re.compile(
    r"^\s*(?:Ans(?:wer)?\s*[.:]|Sol(?:ution)?\s*[.:]|Explanation\s*:|"
    r"PART\s+[A-Z0-9]+|SECTION\s+[A-Z0-9]+|UNIT\s+[IVX0-9]+|CHAPTER\s+\d+)\b",
    re.IGNORECASE,
)

# Page headers/footers or TOC leader lines to ignore
_TOC_LEADER_RE = re.compile(r"\.{4,}\s*\d+\s*$")
_PAGE_NUMBER_LINE_RE = re.compile(r"^\s*(?:page\s*\d+(?:\s*(?:of|/)\s*\d+)?|\d+\s*/\s*\d+|-\s*\d+\s*-)\s*$", re.IGNORECASE)


def _clean_text(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip()


def _is_plausible_plain_question(num: int, rest: str) -> bool:
    """Filter out common false positives for plain '1.' / '1)' / '1:' markers."""
    if num <= 0 or num > 500:
        return False
    # Years like 1995. or 2024:
    if num >= 1900:
        return False
    cleaned = rest.strip()
    if not cleaned:
        return True  # May continue on the next line
    if _TOC_LEADER_RE.search(cleaned):
        return False
    # Reject lines that start with pure numbers/units (e.g., "5. 12.4 18.9" table row)
    if re.match(r"^[\d.,%+\-/*=<>()\s]+$", cleaned):
        return False
    # Must contain alphabetic characters
    if not re.search(r"[A-Za-z]{2,}", cleaned):
        return False
    return True


def _match_question_start(line: str) -> Optional[tuple[int, str, str, bool]]:
    """Return (number, marker, remainder_text, explicit_marker) or None."""
    if _PAGE_NUMBER_LINE_RE.match(line):
        return None
    if _TOC_LEADER_RE.search(line):
        return None

    explicit_match = _EXPLICIT_MARKER_RE.match(line)
    if explicit_match:
        num = int(explicit_match.group("num"))
        marker = explicit_match.group("marker").strip()
        rest = explicit_match.group("rest").strip()
        if num > 0:
            return num, marker, rest, True

    plain_match = _PLAIN_MARKER_RE.match(line)
    if plain_match:
        num = int(plain_match.group("num"))
        marker = plain_match.group("marker").strip()
        rest = plain_match.group("rest").strip()
        if _is_plausible_plain_question(num, rest):
            return num, marker, rest, False

    return None


class QuestionNumberService:
    """Extracts numbered questions from PDF pages without relying on naive digit search."""

    def extract_all_questions(self, pages: List[ExtractedPage]) -> List[ExtractedQuestion]:
        """Scan all pages in order and extract structured numbered questions."""
        flat_lines: List[tuple[int, str]] = []
        for page in pages:
            for raw_line in page.text.splitlines():
                flat_lines.append((page.page_number, raw_line.rstrip()))

        extracted: List[ExtractedQuestion] = []
        idx = 0
        total_lines = len(flat_lines)

        while idx < total_lines:
            page_num, line = flat_lines[idx]
            match = _match_question_start(line)
            if not match:
                idx += 1
                continue

            q_num, marker, rest, explicit = match
            body_parts: List[str] = [rest] if rest else []
            cursor = idx + 1
            blank_streak = 0

            while cursor < total_lines:
                _, next_line = flat_lines[cursor]
                stripped = next_line.strip()

                if not stripped:
                    blank_streak += 1
                    current_text = _clean_text(" ".join(body_parts))
                    # Stop on blank line if we already have a complete question sentence
                    if current_text and (current_text.endswith("?") or current_text.endswith(".") or blank_streak >= 2):
                        break
                    cursor += 1
                    continue

                blank_streak = 0

                if _PAGE_NUMBER_LINE_RE.match(stripped):
                    cursor += 1
                    continue

                if _ANSWER_OR_SECTION_RE.match(stripped):
                    break

                if _match_question_start(next_line):
                    break

                if body_parts and body_parts[-1].rstrip().endswith("?"):
                    # A line ending with '?' completes the question unless the next line is a sub-question part
                    if not re.match(r"^(?:\([a-z0-9]+\)|[a-z]\)|or\b)", stripped, re.IGNORECASE):
                        break

                body_parts.append(stripped)
                cursor += 1

                # Safety cap on unusually long non-question blocks
                if len(body_parts) >= 12:
                    break

            question_text = _clean_text(" ".join(body_parts))
            # Must have meaningful text (not an orphan marker)
            if len(question_text) >= 4 and re.search(r"[A-Za-z]{2,}", question_text):
                context_slice = flat_lines[max(0, idx - 2) : min(total_lines, cursor + 8)]
                surrounding = "\n".join(ln for _, ln in context_slice if ln.strip())
                extracted.append(
                    ExtractedQuestion(
                        question_number=q_num,
                        marker=marker,
                        question_text=question_text,
                        page_number=page_num,
                        explicit_marker=explicit,
                        surrounding_context=surrounding,
                    )
                )

            idx = cursor

        return extracted

    def find_question(
        self,
        pages: List[ExtractedPage],
        question_number: int,
    ) -> QuestionLookupResult:
        """Find a specific numbered question, handling exact, missing, and ambiguous matches."""
        all_questions = self.extract_all_questions(pages)
        matching = [q for q in all_questions if q.question_number == question_number]

        if not matching:
            return QuestionLookupResult(status="not_found", question_number=question_number)

        explicit_matches = [q for q in matching if q.explicit_marker]
        pool = explicit_matches if explicit_matches else matching

        # Deduplicate identical normalized question text on the same page
        deduped: List[ExtractedQuestion] = []
        seen_keys = set()
        for item in pool:
            key = (item.page_number, item.question_text.lower())
            if key not in seen_keys:
                seen_keys.add(key)
                deduped.append(item)

        if len(deduped) == 1:
            return QuestionLookupResult(
                status="found",
                question_number=question_number,
                selected=deduped[0],
                candidates=deduped,
            )

        return QuestionLookupResult(
            status="ambiguous",
            question_number=question_number,
            candidates=deduped,
        )
