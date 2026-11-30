# Step 3 - Question Paper Generation (Pure-Python Standalone Copy)

There are **two separate app entry points**. `standalone_app.py` is the original self-contained Step 3 app and does not import the Group 14 RAG package. `integrated_app.py` uses the Group 14 document extractor and chunker. Choose the one you want to run.

## Included Pure-Python Components

| File | Responsibility |
| --- | --- |
| `models.py` | Pydantic schemas (`PaperConfig`, `SectionBlueprint`, `DifficultyDistribution`, `GeneratedPaper`, `QuestionItem`, `MarkingPoint`, `PYQAnalysis`, `StudyChunk`) and default exam blueprints (`Midsem`, `Endsem`, `Unit Quiz`, `PYQ Mock`, `Custom`). |
| `pyq_analyzer.py` | Analyzes uploaded Previous Year Question Papers (PYQs) to extract recurring high-weightage topics, historical marks patterns, section structures, and Bloom's taxonomy distributions. |
| `paper_generator.py` | Generator for Midsem, Endsem, Custom, and PYQ-guided Mock Papers + **Model Answers** & **Marking Rubrics** via Gemini API (`google-genai` Interactions API, `gemini-3.5-flash-lite` default), with an offline template fallback when no API key is set. |
| `exporters.py` | Renders print-ready University Exam **PDFs**, separate **Answer Key & Marking Scheme PDFs** (via ReportLab), **Markdown**, and **JSON**. |
| `ui_question_paper.py` | Reusable Streamlit UI component with segmented exam presets, interactive blueprint editor, difficulty sliders, PYQ Intelligence Dashboard, dark-theme Plotly charts, and download buttons. |
| `standalone_app.py` | Original independent Streamlit app with PDF/TXT/MD uploads and built-in demo notes + PYQ. |
| `integrated_app.py` | Separate Streamlit app with PDF/PPTX/DOCX/TXT/MD uploads through the Group 14 document pipeline. |

## Run the original standalone app

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r 'step 3/requirements.txt'
python -m streamlit run 'step 3/standalone_app.py'
```

This app needs only its own requirements. It accepts PDF/TXT/MD files and uses PyMuPDF for PDFs.

## Run the integrated app

From the repository root, in the same virtual environment:

```bash
python -m pip install -e '.[test]'
python -m pip install -r 'step 3/requirements.txt'
python -m streamlit run 'step 3/integrated_app.py'
```

This app accepts PDF/PPTX/DOCX/TXT/MD files. It shares extraction and chunking with Tasks 1 and 2 and shows source locations in generated papers. It does not currently call the FAISS search index. For RAG search, run `python -m uvicorn rag_slcm.api:app --reload` separately and open <http://127.0.0.1:8000/docs>.

Both apps have a built-in demo: click **Load Built-In Demo Notes + PYQ**, choose an exam preset, then **Generate Question Paper & Answer Key**. This offline path needs no API key. To use Gemini, place `GEMINI_API_KEY` in the root `.env` file or Streamlit secrets; never commit a key.

The integrated app removes temporary upload files after extraction. For PPTX, DOCX, and TXT, citations use slide, paragraph, table row, or line locations; PDFs use pages. Image-only PDFs still need OCR. The offline generator produces templates for review, not polished AI-authored questions.

## Deploy Step 3 Standalone on Streamlit Cloud

Point Streamlit Community Cloud's main file path to `step 3/standalone_app.py` and set `GEMINI_API_KEY` under **App Settings -> Secrets**.
