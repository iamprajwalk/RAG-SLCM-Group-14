"""One local Streamlit interface for Group 14 Tasks 1–4."""

from __future__ import annotations

import os
import tempfile
from pathlib import Path

import streamlit as st
from dotenv import load_dotenv

from bridge import (
    StandalonePaperGenerator,
    evaluate_quiz,
    generate_mcqs,
    identify_weak_topics,
    normalize_mcqs,
    prepare_upload,
    recommend_revision,
    render_step3_ui,
)
from rag_slcm.answers import answer
from rag_slcm.search import SearchIndex

ROOT = Path(__file__).resolve().parents[1]
load_dotenv(ROOT / ".env")
st.set_page_config(page_title="Group 14 Integrated App", layout="wide")
DEMO_NOTES = (
    "Binary search finds an item in a sorted list by repeatedly halving the search interval. "
    "Its time complexity is O(log n).\n"
    "A binary search tree stores smaller keys on the left and larger keys on the right. "
    "An AVL tree keeps its height balanced with rotations, giving O(log n) search.\n"
    "In operating systems, round robin scheduling assigns each process a fixed time quantum. "
    "Deadlock requires mutual exclusion, hold and wait, no preemption, and circular wait."
)


def initialize() -> None:
    if "group14_workspace" not in st.session_state:
        st.session_state.group14_workspace = tempfile.TemporaryDirectory(prefix="group14-rag-")
    if "group14_index" not in st.session_state:
        st.session_state.group14_index = SearchIndex(
            Path(st.session_state.group14_workspace.name) / "index",
            os.getenv("RAG_EMBEDDING_MODEL", "BAAI/bge-small-en-v1.5"),
        )
    st.session_state.setdefault("group14_study", [])
    st.session_state.setdefault("group14_pyq", [])


def load_files(uploaded, kind: str) -> tuple[int, list[str]]:
    loaded = 0
    errors = []
    state_key = "group14_study" if kind == "study_material" else "group14_pyq"
    for file in uploaded or []:
        try:
            chunks, study_chunks = prepare_upload(file.name, file.getvalue(), kind)
            if kind == "study_material":
                st.session_state.group14_index.add(chunks, file.name)
            existing = [item for item in st.session_state[state_key] if item.doc_name != file.name]
            st.session_state[state_key] = existing + study_chunks
            loaded += 1
        except Exception as exc:
            errors.append(f"{file.name}: {exc}")
    if loaded:
        st.session_state.pop("s3_paper", None)
        st.session_state.pop("group14_quiz", None)
        st.session_state.pop("group14_quiz_report", None)
        st.session_state.pop("group14_answer", None)
    return loaded, errors


def render_search() -> None:
    st.subheader("Ask your study material")
    st.caption("Task 2 prepares the documents; Task 1 searches them and gives cited answers.")
    if not st.session_state.group14_index.chunks:
        st.info("Upload and process study material first.")
        return
    with st.form("group14_ask"):
        question = st.text_input("Your question")
        submitted = st.form_submit_button("Find answer")
    if submitted:
        if not question.strip():
            st.warning("Enter a question first.")
        else:
            try:
                matches = st.session_state.group14_index.search(question, 5)
                st.session_state.group14_answer = answer(question, matches)
            except Exception as exc:
                st.error(f"Could not answer: {exc}")
    result = st.session_state.get("group14_answer")
    if result:
        st.write(result["answer"])
        for source in result["sources"]:
            with st.expander(f"{source['citation']} {source['source']} — {source['location']}"):
                st.write(source["excerpt"])


def render_paper() -> None:
    st.caption("Step 3 creates an exam paper from the same extracted material. It can work offline.")
    generator = StandalonePaperGenerator(
        api_key=os.getenv("GEMINI_API_KEY", ""), model="gemini-3.5-flash-lite"
    )
    render_step3_ui(
        study_chunks=st.session_state.group14_study,
        pyq_chunks=st.session_state.group14_pyq,
        generator=generator,
    )


def render_quiz() -> None:
    st.subheader("MCQ quiz and analytics")
    st.caption("Task 4 generates questions and scores your answers. With a Gemini key, selected study excerpts are sent to Gemini.")
    if not st.session_state.group14_study:
        st.info("Upload and process study material first.")
        return
    if not os.getenv("GEMINI_API_KEY", "").strip():
        st.info("Set GEMINI_API_KEY in a private .env file to generate MCQs. Question paper templates and document search still work without a key.")
        return

    focus = st.text_input("Quiz topic (optional)")
    count = st.slider("Number of questions", 3, 10, 5)
    if st.button("Generate MCQs", type="primary"):
        try:
            index = st.session_state.group14_index
            selected = index.search(focus, 8) if focus.strip() else index.chunks[:8]
            context = "\n\n".join(f"{chunk.source}, {chunk.location}: {chunk.text}" for chunk in selected)
            if not context:
                raise ValueError("No study text is available")
            with st.spinner("Generating MCQs..."):
                st.session_state.group14_quiz = normalize_mcqs(generate_mcqs(context, count))
            st.session_state.pop("group14_quiz_report", None)
            for number in range(10):
                st.session_state.pop(f"group14_choice_{number}", None)
        except Exception as exc:
            st.error(f"Could not generate MCQs: {exc}")

    questions = st.session_state.get("group14_quiz", [])
    if not questions:
        return
    with st.form("group14_quiz_form"):
        answers = {}
        for number, item in enumerate(questions):
            st.markdown(f"**{number + 1}. {item['question']}**")
            answers[number] = st.radio(
                "Choose an answer",
                options=["A", "B", "C", "D"],
                format_func=lambda option, choices=item["options"]: f"{option}. {choices[option]}",
                index=None,
                key=f"group14_choice_{number}",
                label_visibility="collapsed",
            )
        submitted = st.form_submit_button("Score quiz")
    if submitted:
        if any(value is None for value in answers.values()):
            st.warning("Answer every question before scoring.")
        else:
            evaluation = evaluate_quiz(questions, answers)
            performance = identify_weak_topics(evaluation["results"])
            st.session_state.group14_quiz_report = (
                evaluation, performance, recommend_revision(performance)
            )
    report = st.session_state.get("group14_quiz_report")
    if report:
        evaluation, performance, recommendations = report
        st.metric("Quiz score", f"{evaluation['score']:.0f}%")
        st.write("Topic performance", performance)
        for recommendation in recommendations:
            st.write(f"• {recommendation}")
        with st.expander("Review answers"):
            for result in evaluation["results"]:
                st.write(f"**{result['question']}** — {result['correct_answer']}: {result['explanation']}")


def main() -> None:
    initialize()
    st.title("Group 14 — Integrated Study App")
    st.write("Upload once, then search the notes, create an exam paper, or take an MCQ quiz.")
    with st.sidebar:
        st.header("Source material")
        study_files = st.file_uploader(
            "Study material", type=["pdf", "pptx", "docx", "txt", "md"],
            accept_multiple_files=True,
        )
        pyq_files = st.file_uploader(
            "Previous year papers (optional)", type=["pdf", "pptx", "docx", "txt", "md"],
            accept_multiple_files=True,
        )
        if st.button("Process uploaded files", disabled=not (study_files or pyq_files)):
            with st.spinner("Reading and indexing files. The first run may download an embedding model..."):
                study_count, study_errors = load_files(study_files, "study_material")
                pyq_count, pyq_errors = load_files(pyq_files, "pyq")
            if study_count or pyq_count:
                st.success(f"Processed {study_count} study file(s) and {pyq_count} past paper(s).")
            for error in study_errors + pyq_errors:
                st.error(error)
        if st.button("Load demo notes"):
            try:
                chunks, study_chunks = prepare_upload("demo_notes.txt", DEMO_NOTES.encode())
                st.session_state.group14_index.add(chunks, "demo_notes.txt")
                st.session_state.group14_study = [
                    item for item in st.session_state.group14_study
                    if item.doc_name != "demo_notes.txt"
                ] + study_chunks
                st.session_state.pop("s3_paper", None)
                st.session_state.pop("group14_quiz", None)
                st.success("Demo notes loaded.")
            except Exception as exc:
                st.error(f"Could not load demo notes: {exc}")
        st.caption(f"{len(st.session_state.group14_study)} study chunks · {len(st.session_state.group14_pyq)} past-paper chunks")

    search_tab, paper_tab, quiz_tab = st.tabs(["Ask", "Question paper", "MCQ quiz"])
    with search_tab:
        render_search()
    with paper_tab:
        render_paper()
    with quiz_tab:
        render_quiz()


if __name__ == "__main__":
    main()
