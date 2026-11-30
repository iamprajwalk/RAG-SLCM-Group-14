# Step 3 - Question Paper Generation (Pure-Python Standalone Copy)

This folder is a **100% pure-Python, self-contained copy** of all **Step 3 (Question Paper Generation)** components from **ScholarRAG Pro**, designed for effortless standalone execution or drop-in Python backend integration.

## Included Pure-Python Components

| File | Responsibility |
| --- | --- |
| `models.py` | Pydantic schemas (`PaperConfig`, `SectionBlueprint`, `DifficultyDistribution`, `GeneratedPaper`, `QuestionItem`, `MarkingPoint`, `PYQAnalysis`, `StudyChunk`) and default exam blueprints (`Midsem`, `Endsem`, `Unit Quiz`, `PYQ Mock`, `Custom`). |
| `pyq_analyzer.py` | Analyzes uploaded Previous Year Question Papers (PYQs) to extract recurring high-weightage topics, historical marks patterns, section structures, and Bloom's taxonomy distributions. |
| `paper_generator.py` | Pure-Python generator for Midsem, Endsem, Custom, and PYQ-guided Mock Papers + full **Model Answers** & **Marking Rubrics** via Gemini API (`google-genai` Interactions API, `gemini-4-hydrogen` default), with an offline template fallback when no API key is set. |
| `exporters.py` | Renders print-ready University Exam **PDFs**, separate **Answer Key & Marking Scheme PDFs** (via ReportLab), **Markdown**, and **JSON**. |
| `ui_question_paper.py` | Reusable Streamlit UI component with segmented exam presets, interactive blueprint editor, difficulty sliders, PYQ Intelligence Dashboard, dark-theme Plotly charts, and download buttons. |
| `standalone_app.py` | Ready-to-run standalone Streamlit app bundling multi-PDF upload (`pymupdf`), built-in demo notes + PYQ, secure `st.secrets` key handling (never exposed in the browser), and the full Step 3 UI. |

## Run Standalone

```bash
streamlit run "step 3/standalone_app.py"
```

## Deploy Step 3 Standalone on Streamlit Cloud

Point Streamlit Community Cloud's main file path to `step 3/standalone_app.py` and set `GEMINI_API_KEY` under **App Settings -> Secrets**.
