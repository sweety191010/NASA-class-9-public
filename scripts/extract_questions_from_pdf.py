#!/usr/bin/env python3
"""
Extract questions from a PDF (e.g., Gravitation.pdf) and produce a JSON file consumable by the static site.

Heuristics:
- Prefer blocks starting with typical question numbering patterns: Q1., Q. 2, 1), 1., (1), 1-
- Merge subsequent lines until next question start or a hard separator (blank-line run or heading-like line)
- If no numbering exists, fall back to lines ending with a question mark and capture surrounding context

Usage:
  python scripts/extract_questions_from_pdf.py --input /absolute/path/to/Gravitation.pdf --output /absolute/path/to/public/questions.json

Requires:
  pip install -r requirements.txt
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
from dataclasses import dataclass
from typing import List, Optional, Tuple

try:
    import fitz  # PyMuPDF
except Exception as exc:  # pragma: no cover
    print("PyMuPDF is required. Please install dependencies: pip install -r requirements.txt", file=sys.stderr)
    raise


@dataclass
class Question:
    id: int
    number_in_pdf: Optional[int]
    text: str
    page_indices: List[int]


QUESTION_START_RE = re.compile(r"^\s*(?:Q(?:uestion)?\s*[-.:)]?\s*)?(?P<num>\d{1,3})\s*[).:\-]\s+(?P<body>.+)")
ALT_QUESTION_START_RE = re.compile(r"^\s*(?:Q(?:uestion)?\s*[-.:)]?\s*)(?P<num>\d{1,3})\s+(?P<body>.+)")
SUBPART_RE = re.compile(r"^\s*(?:\([a-zA-Z]\)|[a-z]\)|\([ivx]+\))\s+.+")
POSSIBLE_HEADER_RE = re.compile(r"^[A-Z][A-Z\s\-]{4,}$")


def normalize_text(text: str) -> str:
    # Remove hyphenation at line breaks: "gravi-\ntation" -> "gravitation"
    text = re.sub(r"(\w)-\n(\w)", r"\1\2", text)
    # Convert Windows CRLF to LF
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    # Collapse 3+ newlines to 2 to preserve paragraph breaks
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text


def is_probably_heading(line: str) -> bool:
    if not line:
        return False
    line_stripped = line.strip()
    if POSSIBLE_HEADER_RE.match(line_stripped):
        return True
    # Lines that are too short and all-caps words
    if len(line_stripped) <= 4 and line_stripped.isupper():
        return True
    return False


def parse_questions_from_lines(lines: List[Tuple[int, str]]) -> List[Question]:
    questions: List[Question] = []
    current_lines: List[str] = []
    current_pages: List[int] = []
    current_number_in_pdf: Optional[int] = None

    def push_current():
        nonlocal current_lines, current_pages, current_number_in_pdf
        text = " ".join(l.strip() for l in current_lines).strip()
        text = re.sub(r"\s+", " ", text)
        if len(text) >= 10:
            qid = len(questions) + 1
            questions.append(Question(
                id=qid,
                number_in_pdf=current_number_in_pdf,
                text=text,
                page_indices=sorted(set(current_pages)),
            ))
        current_lines = []
        current_pages = []
        current_number_in_pdf = None

    for page_index, raw_line in lines:
        line = raw_line.strip()
        if not line:
            # Blank lines separate content, but allow inside a question
            if current_lines:
                current_lines.append("")
                current_pages.append(page_index)
            continue

        # Skip headings
        if is_probably_heading(line):
            continue

        m = QUESTION_START_RE.match(line) or ALT_QUESTION_START_RE.match(line)
        if m:
            # Start of a new question
            if current_lines:
                push_current()
            num = m.group("num")
            body = m.group("body") if "body" in m.groupdict() else line
            try:
                current_number_in_pdf = int(num)
            except Exception:
                current_number_in_pdf = None
            current_lines = [body]
            current_pages = [page_index]
            continue

        # Subpart likely belongs to current question
        if current_lines and SUBPART_RE.match(line):
            current_lines.append(line)
            current_pages.append(page_index)
            continue

        # Fallback: lines ending with a question mark are likely a question start when none active
        if not current_lines and line.endswith("?"):
            current_number_in_pdf = None
            current_lines = [line]
            current_pages = [page_index]
            continue

        # Otherwise, if we are inside a question, keep appending until next start
        if current_lines:
            current_lines.append(line)
            current_pages.append(page_index)
            continue

        # If we get here, ignore standalone lines not part of questions

    if current_lines:
        push_current()

    return questions


def extract_text_with_pages(pdf_path: str) -> List[Tuple[int, str]]:
    lines_with_pages: List[Tuple[int, str]] = []
    with fitz.open(pdf_path) as doc:
        for page_index, page in enumerate(doc):
            # Use "text" extractor for layout-preserving text
            text = page.get_text("text")
            text = normalize_text(text)
            # Split into lines but keep page index
            for line in text.split("\n"):
                lines_with_pages.append((page_index + 1, line))
    return lines_with_pages


def main() -> int:
    parser = argparse.ArgumentParser(description="Extract questions from a PDF into JSON for the site.")
    parser.add_argument("--input", required=True, help="Absolute path to the input PDF (e.g., /workspace/Gravitation.pdf)")
    parser.add_argument("--output", default="/workspace/public/questions.json", help="Absolute path to output JSON")
    parser.add_argument("--title", default="Gravitation", help="Title for the output metadata")

    args = parser.parse_args()

    input_path = os.path.abspath(args.input)
    output_path = os.path.abspath(args.output)

    if not os.path.isfile(input_path):
        print(f"Input PDF not found: {input_path}", file=sys.stderr)
        return 2

    try:
        lines = extract_text_with_pages(input_path)
        questions = parse_questions_from_lines(lines)
    except Exception as exc:
        print(f"Failed to process PDF: {exc}", file=sys.stderr)
        return 3

    payload = {
        "title": args.title,
        "source_pdf": input_path,
        "total_questions": len(questions),
        "questions": [
            {
                "id": q.id,
                "number_in_pdf": q.number_in_pdf,
                "text": q.text,
                "page_indices": q.page_indices,
            }
            for q in questions
        ],
    }

    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, indent=2)

    print(f"Wrote {len(questions)} questions to {output_path}")
    return 0


if __name__ == "__main__":  # pragma: no cover
    sys.exit(main())