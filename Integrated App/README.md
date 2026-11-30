# Group 14 Integrated App

This new app connects the four tasks while leaving their existing source files untouched:

1. Task 2 extracts and chunks PDF, PPTX, DOCX, TXT, or MD study files.
2. Task 1 builds a local embedding/FAISS/BM25 index and answers questions with citations.
3. Step 3 creates an exam paper and answer key from the extracted text. Past papers can guide it.
4. Task 4 generates MCQs, scores answers, and identifies weak topics.

## Run on Mac

From the repository root:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -e '.[test]'
python -m pip install -r 'Integrated App/requirements.txt'
python -m streamlit run 'Integrated App/app.py'
```

Open the local URL printed by Streamlit. Upload study material in the sidebar and click **Process uploaded files**, or click **Load demo notes**. Then use the **Ask**, **Question paper**, and **MCQ quiz** tabs. The first indexing run downloads a local embedding model and may take a few minutes.

Search and Step 3's offline paper templates work without an API key. Task 4 MCQ generation needs `GEMINI_API_KEY`. To enable it, copy the root `.env.example` to `.env` and add `GEMINI_API_KEY=...`; `.env` is ignored by Git. When Gemini is enabled, exam paper or MCQ generation sends selected study excerpts to the Gemini API. Never commit an API key or private notes.

The integrated app imports the existing Task 1/2 package, Step 3 generator, and Task 4 functions. It does not import the standalone Step 3 app or Task 4's terminal demo. Its per-session search index lives in a temporary directory; uploaded originals are removed immediately after extraction. Image-only scans need OCR, and generated content should be checked before use.

## Checks

```bash
python -m pytest -q 'Integrated App/test_integration.py'
```

These checks use a fake embedder and sample documents, so they do not call Gemini or download an embedding model. The live Gemini path requires your own key and was not exercised by these tests.
