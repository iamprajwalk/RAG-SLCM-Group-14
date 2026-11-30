"""Exercise the adapters without network calls or changes to original tasks."""

import sys
from pathlib import Path

import numpy as np
import pytest
from docx import Document

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "Integrated App"))

from bridge import (  # noqa: E402
    StandalonePaperGenerator,
    evaluate_quiz,
    identify_weak_topics,
    normalize_mcqs,
    prepare_upload,
    recommend_revision,
)
from exporters import PaperExporter  # noqa: E402
from models import PaperConfig, SectionBlueprint  # noqa: E402
from rag_slcm.answers import answer  # noqa: E402
from rag_slcm.search import SearchIndex  # noqa: E402


class FakeEmbedder:
    def encode(self, texts):
        return np.asarray([[text.lower().count("attendance") + 1, 1] for text in texts], dtype="float32")


def test_document_to_search_and_exam_paper(tmp_path, monkeypatch):
    document = Document()
    document.add_paragraph("Attendance must be at least 75 percent for the exam.")
    path = tmp_path / "rules.docx"
    document.save(path)

    chunks, study = prepare_upload(path.name, path.read_bytes())
    assert study[0].citation == "[rules.docx, paragraph 1]"

    index = SearchIndex(tmp_path / "index", "fake", FakeEmbedder())
    assert index.add(chunks, path.name) == 1
    monkeypatch.delenv("RAG_LLM_MODEL", raising=False)
    result = answer("attendance", index.search("attendance", 1))
    assert result["sources"][0]["location"] == "paragraph 1"

    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    config = PaperConfig(sections=[SectionBlueprint(title="Section A", num_questions=1)])
    paper = StandalonePaperGenerator(api_key="").generate(config, study)
    assert paper.used_fallback
    assert "paragraph 1" in PaperExporter.to_markdown(paper, include_answers=True)


def test_task4_quiz_scoring_adapter():
    questions = normalize_mcqs({"questions": [{
        "question": "What is attendance?",
        "options": {"A": "75%", "B": "50%", "C": "25%", "D": "0%"},
        "correct_answer": "A", "topic": "Attendance", "explanation": "The rule says 75%."
    }]})
    result = evaluate_quiz(questions, {0: "B"})
    performance = identify_weak_topics(result["results"])
    assert result["score"] == 0
    assert performance["Attendance"]["status"] == "Weak"
    assert recommend_revision(performance)


def test_upload_validation():
    with pytest.raises(ValueError, match="Upload a PDF"):
        prepare_upload("notes.exe", b"text")
    with pytest.raises(ValueError, match="No readable text"):
        prepare_upload("empty.txt", b"")
