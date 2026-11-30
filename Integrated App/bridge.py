"""Adapters that connect the four existing tasks without editing their files."""

from __future__ import annotations

import re
import sys
import tempfile
from dataclasses import replace
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
for folder in (ROOT / "step 3", ROOT / "Task 4", ROOT / "Task 5", ROOT / "Extra"):
    if str(folder) not in sys.path:
        sys.path.insert(0, str(folder))

from rag_slcm.chunking import Chunk, chunk_passages
from rag_slcm.documents import Passage, extract

from models import StudyChunk
from paper_generator import StandalonePaperGenerator
from pyq_analyzer import PYQAnalyzer, extract_topics
from ui_question_paper import render_step3_ui
from mcq_generator import generate_mcqs
from quiz_analytics import evaluate_quiz, identify_weak_topics, recommend_revision

SUPPORTED = {".pdf", ".pptx", ".docx", ".txt", ".md"}
MAX_BYTES = 20 * 1024 * 1024


def prepare_upload(name: str, data: bytes, kind: str = "study_material") -> tuple[list[Chunk], list[StudyChunk]]:
    """Run Task 2 extraction/chunking and adapt the results for Step 3."""
    safe_name = Path(name.replace("\\", "/")).name
    suffix = Path(safe_name).suffix.lower()
    if not safe_name or suffix not in SUPPORTED:
        raise ValueError("Upload a PDF, PPTX, DOCX, TXT, or MD file")
    if len(data) > MAX_BYTES:
        raise ValueError("File exceeds 20 MB")
    if suffix == ".md":
        passages = [Passage(line, safe_name, f"line {number}")
                    for number, line in enumerate(data.decode("utf-8-sig").splitlines(), 1)]
    else:
        with tempfile.TemporaryDirectory() as directory:
            temporary = Path(directory) / f"upload{suffix}"
            temporary.write_bytes(data)
            passages = [replace(p, source=safe_name) for p in extract(temporary)]
    chunks = chunk_passages(passages)
    if not chunks:
        raise ValueError("No readable text found; scanned PDFs need OCR")
    study_chunks = []
    for chunk in chunks:
        page_match = re.fullmatch(r"page (\d+)", chunk.location)
        study_chunks.append(StudyChunk(
            doc_name=safe_name,
            page_number=int(page_match.group(1)) if page_match else 1,
            source_location=chunk.location,
            section_heading=chunk.location,
            text=chunk.text,
            doc_type=kind,
            topics=extract_topics(chunk.text, top_n=4),
        ))
    return chunks, study_chunks


def normalize_mcqs(payload: Any) -> list[dict[str, Any]]:
    """Validate the shape returned by Task 4 before presenting a quiz."""
    questions = payload.get("questions") if isinstance(payload, dict) else payload
    if not isinstance(questions, list) or not questions:
        raise ValueError("MCQ generator returned no questions")
    normalized = []
    for number, question in enumerate(questions, 1):
        if not isinstance(question, dict):
            raise ValueError(f"Question {number} has an invalid format")
        options = question.get("options")
        if not isinstance(options, dict) or set(options) != {"A", "B", "C", "D"}:
            raise ValueError(f"Question {number} must have options A, B, C, and D")
        correct = str(question.get("correct_answer", "")).strip().upper()
        if correct not in options or not str(question.get("question", "")).strip():
            raise ValueError(f"Question {number} is missing its question or correct answer")
        normalized.append({
            "question": str(question["question"]),
            "options": {key: str(options[key]) for key in "ABCD"},
            "correct_answer": correct,
            "topic": str(question.get("topic") or "General"),
            "explanation": str(question.get("explanation") or ""),
        })
    return normalized
