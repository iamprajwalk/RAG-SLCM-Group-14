# RAG-SLCM | Group 14

The Data Alchemists (TDA) — Project 1, Retrieval-Augmented Generation.

This Python backend covers **Task 2 (document processing)** and **Task 1 (core RAG pipeline)**. It reads PDF, PowerPoint, Word, and text files; keeps page/slide/paragraph/line citations; splits text into overlapping chunks; embeds chunks locally; saves a FAISS index; combines semantic and BM25 keyword results; and exposes a FastAPI interface.

## Start on Mac

From this repository folder, run:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -e '.[test]'
python -m uvicorn rag_slcm.api:app --reload
```

Open <http://127.0.0.1:8000/docs> to try the API. The first upload downloads the local embedding model, so it may take a few minutes. Later runs use the cached model. Python 3.14.6 was used during development.

## API contract for teammates

| Method | Path | Input | Output |
|---|---|---|---|
| `GET` | `/health` | None | `{ "status": "ok", "chunks": 0 }` |
| `POST` | `/documents` | multipart field `file` (`.pdf`, `.pptx`, `.docx`, `.txt`; max 20 MB) | `{ "document": "rules.pdf", "chunks": 8 }` |
| `GET` | `/documents` | None | `{ "documents": ["rules.pdf"] }` |
| `POST` | `/query` | `{ "question": "What is attendance?", "top_k": 5 }` | `{ "answer": "... [1]", "sources": [{ "citation": "[1]", "source": "rules.pdf", "location": "page 2", "excerpt": "..." }], "mode": "retrieval_only" }` |

`top_k` is optional (1–20). Uploading another file with the same name replaces its indexed chunks. `mode` is `retrieval_only`, `generated`, or `no_results`. The frontend can show `answer` and render each `sources` item beneath it. The API serves local development; add authentication and access controls before exposing it publicly.

Example commands while the server is running:

```bash
curl -F 'file=@/path/to/your/notes.pdf' http://127.0.0.1:8000/documents
curl -H 'Content-Type: application/json' -d '{"question":"What are the exam rules?","top_k":5}' http://127.0.0.1:8000/query
```

## Optional answer generation

Without an LLM, `/query` returns the most relevant passages with citations. To generate a concise answer using any OpenAI-compatible chat service, copy `.env.example` to `.env` and set `RAG_LLM_MODEL`, `RAG_LLM_API_KEY`, and optionally `RAG_LLM_BASE_URL`. For a local Ollama server, use its OpenAI-compatible `/v1` URL and any nonempty placeholder key. Keep `.env` private; it is ignored by Git.

## Configuration and limitations

`RAG_DATA_DIR` defaults to `./data`; `RAG_EMBEDDING_MODEL` defaults to `BAAI/bge-small-en-v1.5`; chunk size and overlap default to 180 and 35 words. The model name is recorded in the index; use a new data directory when changing models. The API does not run OCR, so image-only scans yield no text. Complex Word layouts may have paragraph and table references separately. Retrieval supplies source excerpts, but generated wording still needs human review for high-stakes use.

Run checks with `python -m pytest -q`. The index and document uploads stay under ignored `data/` and are never committed.

## Question paper app (Step 3)

Step 3 has two distinct apps. Install its packages with `python -m pip install -r 'step 3/requirements.txt'`. Run the original independent app with `python -m streamlit run 'step 3/standalone_app.py'`. Run the version that shares this backend's PDF/PPTX/DOCX/TXT extractor and chunker with `python -m streamlit run 'step 3/integrated_app.py'` after installing the root package. Both have a built-in demo that works without an API key. See [Step 3 instructions](step%203/README.md) for exact setup and limitations.
