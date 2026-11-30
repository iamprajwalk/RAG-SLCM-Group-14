"""Extract source-labelled text from supported files."""
from dataclasses import dataclass
from pathlib import Path

from docx import Document
from pptx import Presentation
from pypdf import PdfReader

SUPPORTED = {".pdf", ".pptx", ".docx", ".txt"}


@dataclass(frozen=True)
class Passage:
    text: str
    source: str
    location: str


def extract(path: Path) -> list[Passage]:
    path = Path(path)
    suffix = path.suffix.lower()
    if suffix not in SUPPORTED:
        raise ValueError(f"Unsupported document type: {suffix}")
    passages: list[Passage] = []

    def add(text: str | None, location: str) -> None:
        cleaned = " ".join((text or "").split())
        if cleaned:
            passages.append(Passage(cleaned, path.name, location))

    if suffix == ".pdf":
        for number, page in enumerate(PdfReader(str(path)).pages, 1):
            add(page.extract_text(), f"page {number}")
    elif suffix == ".pptx":
        for number, slide in enumerate(Presentation(str(path)).slides, 1):
            for shape in slide.shapes:
                if shape.has_text_frame:
                    add(shape.text, f"slide {number}")
                if shape.has_table:
                    for row in shape.table.rows:
                        add(" | ".join(cell.text for cell in row.cells), f"slide {number}")
    elif suffix == ".docx":
        document = Document(str(path))
        for number, paragraph in enumerate(document.paragraphs, 1):
            add(paragraph.text, f"paragraph {number}")
        for table_number, table in enumerate(document.tables, 1):
            for row_number, row in enumerate(table.rows, 1):
                add(" | ".join(cell.text for cell in row.cells),
                    f"table {table_number}, row {row_number}")
    else:
        for number, line in enumerate(path.read_text(encoding="utf-8-sig").splitlines(), 1):
            add(line, f"line {number}")
    return passages
