# Step 3 - Question Paper Generation (Pure-Python Standalone Copy)

This folder contains the question paper app. Its uploader uses the Group 14 document extractor and chunker, so install the root Python package before running it.

## Included Pure-Python Components

| File | Responsibility |
| --- | --- |
| `models.py` | Pydantic schemas (`PaperConfig`, `SectionBlueprint`, `DifficultyDistribution`, `GeneratedPaper`, `QuestionItem`, `MarkingPoint`, `PYQAnalysis`, `StudyChunk`) and default exam blueprints (`Midsem`, `Endsem`, `Unit Quiz`, `PYQ Mock`, `Custom`). |
| `pyq_analyzer.py` | Analyzes uploaded Previous Year Question Papers (PYQs) to extract recurring high-weightage topics, historical marks patterns, section structures, and Bloom's taxonomy distributions. |
| `paper_generator.py` | Generator for Midsem, Endsem, Custom, and PYQ-guided Mock Papers + **Model Answers** & **Marking Rubrics** via Gemini API (`google-genai` Interactions API, `gemini-3.5-flash-lite` default), with an offline template fallback when no API key is set. |
| `exporters.py` | Renders print-ready University Exam **PDFs**, separate **Answer Key & Marking Scheme PDFs** (via ReportLab), **Markdown**, and **JSON**. |
| `ui_question_paper.py` | Reusable Streamlit UI component with segmented exam presets, interactive blueprint editor, difficulty sliders, PYQ Intelligence Dashboard, dark-theme Plotly charts, and download buttons. |
| `standalone_app.py` | Streamlit app with PDF/PPTX/DOCX/TXT/MD uploads, built-in demo notes + PYQ, optional server-side `st.secrets` key handling, and the Step 3 UI. |

## Run Standalone

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -e '.[test]'
python -m pip install -r 'step 3/requirements.txt'
python -m streamlit run 'step 3/standalone_app.py'
```

Open the local URL printed by Streamlit. Click **Load Built-In Demo Notes + PYQ**, choose an exam preset, then **Generate Question Paper & Answer Key**. This offline path needs no API key. To use Gemini, place `GEMINI_API_KEY` in the root `.env` file or Streamlit secrets; never commit a key. The RAG API is a separate service: run `python -m uvicorn rag_slcm.api:app --reload` in another Terminal tab if you also want document search at <http://127.0.0.1:8000/docs>.

Uploaded files are processed in memory and removed after extraction. Step 3 shares the extraction and chunking code with Tasks 1 and 2, but its paper generator does not currently call the FAISS search index. For PPTX, DOCX, and TXT, citations use slide, paragraph, table row, or line locations; PDFs use pages. Image-only PDFs still need OCR. The offline generator produces templates for review, not polished AI-authored questions.

## Deploy Step 3 Standalone on Streamlit Cloud

Point Streamlit Community Cloud's main file path to `step 3/standalone_app.py` and set `GEMINI_API_KEY` under **App Settings -> Secrets**.
