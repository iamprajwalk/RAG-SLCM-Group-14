# Task 2 — Document Processing

**Owner:** Prajwal / Group 14

This task reads study material and prepares cited text chunks for Task 1. The working Python files are in the shared [`src/rag_slcm/`](../src/rag_slcm/) package:

| File | Purpose |
| --- | --- |
| [`documents.py`](../src/rag_slcm/documents.py) | Extract text from PDF, PPTX, DOCX, and TXT with page, slide, paragraph, table row, or line locations |
| [`chunking.py`](../src/rag_slcm/chunking.py) | Split extracted text into overlapping chunks while keeping source locations |

## Check it on Mac

From the repository root:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -e '.[test]'
python -m pytest tests/test_pipeline.py -q
```

Task 2 runs inside the Task 1 API when a document is uploaded. Its files stay together in the Python package so the app imports them correctly. Image-only PDFs need OCR, which is not included.
