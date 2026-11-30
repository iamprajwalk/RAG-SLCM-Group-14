"""FastAPI contract for teammates' frontend and integration code."""
import os
import uuid
from dataclasses import replace
from pathlib import Path

from dotenv import load_dotenv
from fastapi import FastAPI, File, HTTPException, UploadFile
from pydantic import BaseModel, Field

from .answers import answer
from .chunking import chunk_passages
from .documents import SUPPORTED, extract
from .search import SearchIndex

load_dotenv()


class Query(BaseModel):
    question: str = Field(min_length=1)
    top_k: int = Field(default=5, ge=1, le=20)


def create_app(index: SearchIndex | None = None) -> FastAPI:
    data_dir = Path(os.getenv("RAG_DATA_DIR", "data"))
    if index is None:
        index = SearchIndex(data_dir / "index", os.getenv(
            "RAG_EMBEDDING_MODEL", "BAAI/bge-small-en-v1.5"))
    app = FastAPI(title="Group 14 RAG-SLCM API", version="0.1.0")
    app.state.index = index

    @app.get("/health")
    def health():
        return {"status": "ok", "chunks": len(index.chunks)}

    @app.get("/documents")
    def documents():
        return {"documents": sorted({chunk.source for chunk in index.chunks})}

    @app.post("/documents")
    async def upload(file: UploadFile = File(...)):
        name = Path((file.filename or "").replace("\\", "/")).name
        if not name or Path(name).suffix.lower() not in SUPPORTED:
            raise HTTPException(400, "Upload a PDF, PPTX, DOCX, or TXT file")
        raw = await file.read(20 * 1024 * 1024 + 1)
        if len(raw) > 20 * 1024 * 1024:
            raise HTTPException(413, "File exceeds 20 MB")
        upload_dir = data_dir / "uploads"
        upload_dir.mkdir(parents=True, exist_ok=True)
        path = upload_dir / f"{uuid.uuid4().hex}{Path(name).suffix.lower()}"
        path.write_bytes(raw)
        try:
            passages = [replace(p, source=name) for p in extract(path)]
            if not passages:
                raise HTTPException(422, "No readable text found; scanned images need OCR")
            chunks = chunk_passages(passages,
                size=int(os.getenv("RAG_CHUNK_WORDS", "180")),
                overlap=int(os.getenv("RAG_CHUNK_OVERLAP", "35")))
            count = index.add(chunks, name)
        except HTTPException:
            raise
        except (ValueError, OSError, KeyError) as exc:
            raise HTTPException(422, f"Could not process document: {exc}") from exc
        finally:
            path.unlink(missing_ok=True)
        return {"document": name, "chunks": count}

    @app.post("/query")
    def query(body: Query):
        chunks = index.search(body.question, body.top_k)
        return answer(body.question, chunks)

    return app


app = create_app()
