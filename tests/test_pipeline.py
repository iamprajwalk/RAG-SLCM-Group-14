from io import BytesIO

import numpy as np
from docx import Document
from fastapi.testclient import TestClient
from pptx import Presentation
from reportlab.pdfgen import canvas

from rag_slcm.api import create_app
from rag_slcm.chunking import chunk_passages
from rag_slcm.documents import Passage, extract
from rag_slcm.search import SearchIndex


class FakeEmbedder:
    def encode(self, texts):
        return np.asarray([[text.lower().count("attendance") + 1,
                            text.lower().count("exam") + 1] for text in texts], dtype="float32")


def test_extract_all_formats(tmp_path):
    txt = tmp_path / "notes.txt"
    txt.write_text("Attendance is required.\nExams follow.")
    assert [p.location for p in extract(txt)] == ["line 1", "line 2"]

    docx = tmp_path / "rules.docx"
    document = Document()
    document.add_paragraph("Attendance rules")
    table = document.add_table(rows=1, cols=1)
    table.cell(0, 0).text = "Exam schedule"
    document.save(docx)
    assert {p.location for p in extract(docx)} == {"paragraph 1", "table 1, row 1"}

    pptx = tmp_path / "slides.pptx"
    slides = Presentation()
    slide = slides.slides.add_slide(slides.slide_layouts[6])
    box = slide.shapes.add_textbox(0, 0, 1000000, 1000000)
    box.text = "Attendance policy"
    slides.save(pptx)
    assert extract(pptx)[0].location == "slide 1"

    pdf = tmp_path / "handbook.pdf"
    pdf_canvas = canvas.Canvas(str(pdf))
    pdf_canvas.drawString(72, 720, "Exam timetable")
    pdf_canvas.save()
    assert "Exam timetable" in extract(pdf)[0].text
    assert extract(pdf)[0].location == "page 1"


def test_chunk_overlap_and_index_persistence(tmp_path):
    passages = [Passage("one two three four five six", "rules.txt", "line 1")]
    chunks = chunk_passages(passages, size=4, overlap=2)
    assert [chunk.text for chunk in chunks] == ["one two three four", "three four five six"]
    index = SearchIndex(tmp_path, "fake", FakeEmbedder())
    assert index.add(chunks, "rules.txt") == 2
    assert index.search("three", 1)[0].source == "rules.txt"
    restored = SearchIndex(tmp_path, "fake", FakeEmbedder())
    assert len(restored.chunks) == 2
    assert restored.add([chunk_passages([Passage("new attendance", "rules.txt", "line 2")])[0]], "rules.txt") == 1
    assert len(restored.chunks) == 1


def test_api_upload_query_and_citation(tmp_path, monkeypatch):
    monkeypatch.setenv("RAG_DATA_DIR", str(tmp_path))
    monkeypatch.delenv("RAG_LLM_MODEL", raising=False)
    index = SearchIndex(tmp_path / "index", "fake", FakeEmbedder())
    client = TestClient(create_app(index))
    response = client.post("/documents", files={"file": ("policy.txt", BytesIO(
        b"Attendance must be at least 75 percent."), "text/plain")})
    assert response.status_code == 200
    assert response.json()["chunks"] == 1
    result = client.post("/query", json={"question": "What is attendance?"}).json()
    assert result["mode"] == "retrieval_only"
    assert result["sources"][0]["source"] == "policy.txt"
    assert result["sources"][0]["location"] == "line 1"
    assert "[1]" in result["answer"]
    assert client.get("/documents").json() == {"documents": ["policy.txt"]}
