"""Check that the question paper app can use the shared document pipeline."""

import sys
from pathlib import Path

from docx import Document


STEP3_DIR = Path(__file__).resolve().parents[1] / "step 3"
sys.path.insert(0, str(STEP3_DIR))

from integrated_app import _extract_chunks_from_upload  # noqa: E402
from standalone_app import _extract_chunks_from_upload as standalone_extract  # noqa: E402
from models import PaperConfig, SectionBlueprint  # noqa: E402
from paper_generator import StandalonePaperGenerator  # noqa: E402
from exporters import PaperExporter  # noqa: E402


class Upload:
    def __init__(self, name: str, content: bytes):
        self.name = name
        self.content = content

    def getvalue(self) -> bytes:
        return self.content


def test_step3_docx_upload_and_offline_export(tmp_path):
    document = Document()
    document.add_paragraph("Attendance requires 75 percent presence for examinations.")
    path = tmp_path / "course.docx"
    document.save(path)
    chunks = _extract_chunks_from_upload(Upload(path.name, path.read_bytes()), "study_material")
    assert len(chunks) == 1
    assert chunks[0].citation == "[course.docx, paragraph 1]"

    config = PaperConfig(sections=[SectionBlueprint(title="Section A", num_questions=1)])
    paper = StandalonePaperGenerator(api_key="").generate(config, chunks)
    question = paper.sections[0].questions[0]
    assert question.source_location == "paragraph 1"
    assert "course.docx, paragraph 1" in PaperExporter.to_markdown(paper, include_answers=True)
    assert PaperExporter.to_pdf_bytes(paper, include_answers=False).startswith(b"%PDF")


def test_standalone_upload_remains_independent():
    chunks = standalone_extract(Upload("notes.txt", b"Attendance requires 75 percent presence."), "study_material")
    assert chunks[0].doc_name == "notes.txt"
    assert chunks[0].text.startswith("Attendance")
