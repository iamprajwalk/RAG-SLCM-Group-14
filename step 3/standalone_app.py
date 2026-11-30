"""Step 3 - Standalone Pure-Python Streamlit App for Question Paper Generation.

Run independently via:
    streamlit run "step 3/standalone_app.py"
"""

from __future__ import annotations

import os
import sys
import tempfile
from pathlib import Path

STEP3_DIR = Path(__file__).resolve().parent
if str(STEP3_DIR) not in sys.path:
    sys.path.insert(0, str(STEP3_DIR))

import streamlit as st
from dotenv import load_dotenv
from rag_slcm.chunking import chunk_passages
from rag_slcm.documents import Passage, extract

from models import StudyChunk
from paper_generator import StandalonePaperGenerator
from pyq_analyzer import extract_topics
from ui_question_paper import render_step3_ui

load_dotenv()

st.set_page_config(
    page_title="Step 3 - Question Paper Studio",
    layout="wide",
)

STEP3_CSS = """
<style>
    .stApp {
        background:
            radial-gradient(circle at 12% 14%, rgba(56, 189, 248, 0.16) 0%, transparent 42%),
            radial-gradient(circle at 86% 24%, rgba(99, 102, 241, 0.18) 0%, transparent 46%),
            linear-gradient(180deg, #020617 0%, #070f24 55%, #020617 100%) !important;
        background-attachment: fixed !important;
    }
    .s3-hero {
        background: linear-gradient(135deg, rgba(15, 23, 42, 0.88), rgba(30, 58, 138, 0.55), rgba(8, 145, 178, 0.42));
        border: 1px solid rgba(56, 189, 248, 0.28);
        border-radius: 16px;
        padding: 1.35rem 1.75rem;
        margin-bottom: 1.2rem;
    }
    .s3-hero h1 {
        margin: 0;
        font-size: 1.75rem;
        color: #ffffff;
    }
    .s3-hero p {
        margin: 0.3rem 0 0 0;
        color: #cbd5e1;
        font-size: 0.92rem;
    }
</style>
"""


def _get_server_api_key() -> str:
    """Read GEMINI_API_KEY from Streamlit Secrets or .env without exposing to browser."""
    try:
        sec = st.secrets.get("GEMINI_API_KEY", "")
        if sec:
            return str(sec).strip()
    except Exception:
        pass
    env_key = os.getenv("GEMINI_API_KEY", "").strip()
    return "" if env_key == "your_gemini_api_key_here" else env_key


DEMO_STUDY_CHUNKS = [
    StudyChunk(
        doc_name="Data_Structures_Notes.pdf",
        page_number=1,
        section_heading="Asymptotic Analysis & Master Theorem",
        text=(
            "Big-O O(g(n)) gives an asymptotic upper bound, Omega(g(n)) gives a lower bound, and Theta(g(n)) "
            "gives a tight bound. The Master Theorem solves T(n) = aT(n/b) + f(n) across three cases. "
            "Merge Sort satisfies T(n) = 2T(n/2) + O(n) -> Theta(n log n); QuickSort averages O(n log n) "
            "but has O(n^2) worst-case complexity."
        ),
        topics=["Asymptotic Analysis", "Master Theorem", "Merge Sort"],
    ),
    StudyChunk(
        doc_name="Data_Structures_Notes.pdf",
        page_number=2,
        section_heading="AVL Trees, Red-Black Trees & Heaps",
        text=(
            "AVL Trees enforce balance factor BF = height(left) - height(right) in {-1, 0, +1} using LL, RR, "
            "LR, and RL rotations in O(1) pointer updates, guaranteeing O(log n) search, insert, and delete. "
            "Binary Heaps support O(n) bottom-up build-heap and O(log n) insert/extract-min."
        ),
        topics=["AVL Trees", "Rotations", "Binary Heaps"],
    ),
    StudyChunk(
        doc_name="Operating_Systems_Notes.pdf",
        page_number=1,
        section_heading="CPU Scheduling & Deadlocks",
        text=(
            "CPU Scheduling compares FCFS (Convoy Effect), SJF/SRTF (minimum average waiting time, risk of starvation), "
            "and Round Robin (fair time quantum q). Coffman's four necessary deadlock conditions are Mutual Exclusion, "
            "Hold and Wait, No Preemption, and Circular Wait. Banker's Algorithm avoids deadlock via safe-state checks."
        ),
        topics=["CPU Scheduling", "Deadlock", "Banker Algorithm"],
    ),
    StudyChunk(
        doc_name="DBMS_Notes.pdf",
        page_number=1,
        section_heading="Normalization, ACID & B+ Trees",
        text=(
            "Normalization progresses through 1NF, 2NF, 3NF (no transitive dependencies), and BCNF (every non-trivial "
            "FD X -> A has X as a superkey). Transactions enforce ACID via Write-Ahead Logging and Strict 2PL. "
            "B+ Trees store data pointers in linked leaf nodes for high fan-out and fast range scans."
        ),
        topics=["Normalization", "ACID Transactions", "B+ Trees"],
    ),
]

DEMO_PYQ_CHUNKS = [
    StudyChunk(
        doc_name="CS301_Endsem_PYQ_2025.pdf",
        page_number=1,
        doc_type="pyq",
        section_heading="Endsem 2025",
        text=(
            "SECTION A - Short Answer (5 x 2 = 10 Marks)\n"
            "Q1. Define Big-O, Omega, and Theta notations. [2 Marks]\n"
            "Q2. State Coffman's four necessary conditions for deadlock. [2 Marks]\n"
            "Q3. Distinguish between 3NF and BCNF. [2 Marks]\n"
            "SECTION B - Analytical (4 x 5 = 20 Marks)\n"
            "Q4. Solve T(n) = 2T(n/2) + n using the Master Theorem. [5 Marks]\n"
            "Q5. Explain AVL Tree LL, RR, LR, and RL rotations with examples. [5 Marks]\n"
            "Q6. Compare FCFS, SJF, and Round Robin CPU scheduling. [5 Marks]\n"
            "SECTION C - Long Descriptive (2 x 10 = 20 Marks)\n"
            "Q7. Explain ACID properties, Strict 2PL, and B+ Tree indexing in DBMS. [10 Marks]"
        ),
    )
]


def _extract_chunks_from_upload(uploaded_file, doc_type: str) -> list[StudyChunk]:
    raw = uploaded_file.getvalue()
    name = uploaded_file.name
    suffix = Path(name).suffix.lower()
    if suffix == ".md":
        passages = [Passage(raw.decode("utf-8-sig"), name, "document")]
    else:
        with tempfile.TemporaryDirectory() as directory:
            source = Path(directory) / Path(name).name
            source.write_bytes(raw)
            passages = [Passage(p.text, name, p.location) for p in extract(source)]
    return [
        StudyChunk(
            doc_name=name,
            page_number=int(chunk.location.removeprefix("page ")) if chunk.location.startswith("page ") else 1,
            source_location=chunk.location,
            section_heading=chunk.location,
            text=chunk.text,
            doc_type=doc_type,
            topics=extract_topics(chunk.text, top_n=4),
        )
        for chunk in chunk_passages(passages)
    ]


def main() -> None:
    st.markdown(STEP3_CSS, unsafe_allow_html=True)
    st.markdown(
        """
        <div class="s3-hero">
            <h1>Step 3 - Question Paper Studio (Standalone Python)</h1>
            <p>Self-contained Question Paper Generation module: Midsem & Endsem Papers, PYQ Pattern Analysis, Answer Keys, Marking Rubrics & PDF Exports.</p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    st.session_state.setdefault("s3_study_chunks", [])
    st.session_state.setdefault("s3_pyq_chunks", [])

    with st.sidebar:
        st.markdown("## Gemini API Settings")
        model = st.selectbox(
            "Gemini Model",
            ["gemini-3.5-flash-lite", "gemini-3.5-flash"],
        )
        server_key = _get_server_api_key()
        if server_key:
            st.success(f"Gemini Live ({model}) - Server key active")
            with st.expander("Override with your own API key (optional)", expanded=False):
                override_key = st.text_input("Custom Gemini API Key", value="", type="password")
            api_key = override_key.strip() or server_key
        else:
            api_key = st.text_input("Gemini API Key", value="", type="password").strip()
            if api_key:
                st.success(f"Gemini Live ({model})")
            else:
                st.info("Offline template mode - add a key for Gemini generation")

        st.divider()
        st.markdown("## Upload Source Material")
        study_uploads = st.file_uploader(
            "Study Material (PDF/PPTX/DOCX/TXT/MD)", type=["pdf", "pptx", "docx", "txt", "md"], accept_multiple_files=True
        )
        pyq_uploads = st.file_uploader(
            "Previous Year Papers / PYQs (Optional)", type=["pdf", "pptx", "docx", "txt", "md"], accept_multiple_files=True
        )
        if st.button("Load Uploaded Files", width="stretch", disabled=not (study_uploads or pyq_uploads)):
            try:
                for f in study_uploads or []:
                    new = _extract_chunks_from_upload(f, "study_material")
                    st.session_state["s3_study_chunks"] = [c for c in st.session_state["s3_study_chunks"] if c.doc_name != f.name] + new
                for f in pyq_uploads or []:
                    new = _extract_chunks_from_upload(f, "pyq")
                    st.session_state["s3_pyq_chunks"] = [c for c in st.session_state["s3_pyq_chunks"] if c.doc_name != f.name] + new
                st.session_state.pop("s3_paper", None)
                st.success("Files loaded!")
                st.rerun()
            except (ValueError, OSError) as exc:
                st.error(f"Could not read uploaded file: {exc}")

        if st.button("Load Built-In Demo Notes + PYQ", type="primary", width="stretch"):
            st.session_state["s3_study_chunks"] = list(DEMO_STUDY_CHUNKS)
            st.session_state["s3_pyq_chunks"] = list(DEMO_PYQ_CHUNKS)
            st.success("Demo Course Notes + PYQ loaded!")
            st.rerun()

        st.divider()
        c1, c2 = st.columns(2)
        c1.metric("Study Chunks", len(st.session_state["s3_study_chunks"]))
        c2.metric("PYQ Chunks", len(st.session_state["s3_pyq_chunks"]))

    generator = StandalonePaperGenerator(api_key=api_key, model=model)
    render_step3_ui(
        study_chunks=st.session_state["s3_study_chunks"],
        pyq_chunks=st.session_state["s3_pyq_chunks"],
        generator=generator,
    )


if __name__ == "__main__":
    main()
