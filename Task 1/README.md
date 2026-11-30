# Task 1 — Core RAG Pipeline

**Owner:** Prajwal / Group 14

This task finds relevant passages from uploaded documents and answers questions with source citations. The working Python files are in the shared [`src/rag_slcm/`](../src/rag_slcm/) package:

| File | Purpose |
| --- | --- |
| [`search.py`](../src/rag_slcm/search.py) | Local embeddings, FAISS search, and BM25 keyword search |
| [`answers.py`](../src/rag_slcm/answers.py) | Cited answers and optional language model generation |
| [`api.py`](../src/rag_slcm/api.py) | FastAPI upload and question endpoints |

## Run on Mac

From the repository root:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -e '.[test]'
python -m uvicorn rag_slcm.api:app --reload
```

Open <http://127.0.0.1:8000/docs>. Upload a file with `POST /documents`, then ask a question with `POST /query`. The first upload may download the local embedding model. An API key is optional; without one, the app returns relevant source passages.

Task 1 uses Task 2's document extraction and chunking code. See the [root README](../README.md) for the API contract and configuration.
