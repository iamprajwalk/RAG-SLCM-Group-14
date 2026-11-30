"""The complete Group 14 student learning app."""

from __future__ import annotations

import os
import tempfile
from pathlib import Path

import streamlit as st
from dotenv import load_dotenv

from bridge import (
    PYQAnalyzer,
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
from features import adaptive_focus, coverage_report, revision_plan, syllabus_topics
from ui import render_header, render_overview, render_quiz_dashboard, render_source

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
    st.session_state.setdefault("group14_syllabus_text", "")
    st.session_state.setdefault("group14_history", [])
    if "group14_next_focus" in st.session_state:
        st.session_state.group14_quiz_focus = st.session_state.pop("group14_next_focus")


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
        st.session_state.group14_history = []
    return loaded, errors


def render_search() -> None:
    st.subheader("Ask your study material")
    st.caption("Each answer is grounded in the notes you uploaded. Open a source to check the passage.")
    if not st.session_state.group14_index.chunks:
        st.info("Upload and process study material first.")
        return
    question = st.chat_input("Ask a question about your notes")
    if question:
        try:
            matches = st.session_state.group14_index.search(question, 5)
            result = answer(question, matches)
            st.session_state.group14_history.append((question, result))
        except Exception as exc:
            st.error(f"Could not answer: {exc}")
    for asked, result in st.session_state.group14_history:
        with st.chat_message("user"):
            st.write(asked)
        with st.chat_message("assistant"):
            st.write(result["answer"])
            if result.get("mode") == "retrieval_only":
                st.caption("Showing matching passages from your notes")
            for source in result["sources"]:
                render_source(source)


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

    focus = st.text_input("Quiz topic (optional)", key="group14_quiz_focus")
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
        render_quiz_dashboard(evaluation, performance, recommendations)
        with st.expander("Review answers"):
            for result in evaluation["results"]:
                st.write(f"**{result['question']}** — correct answer: {result['correct_answer']}")
                st.write(result["explanation"])


def study_plan() -> list[dict]:
    topics = syllabus_topics(st.session_state.get("group14_syllabus_text", ""))
    coverage = coverage_report(topics, st.session_state.group14_study)
    analysis = PYQAnalyzer().analyze_chunks(st.session_state.group14_pyq)
    report = st.session_state.get("group14_quiz_report")
    quiz_results = report[0]["results"] if report else []
    return revision_plan(coverage, analysis.top_recurring_topics, quiz_results)


def render_study_plan() -> None:
    st.subheader("Your study plan")
    st.caption("Add syllabus topics, then see what your notes cover and what to revise next.")
    st.text_area(
        "Syllabus topics (one per line)",
        key="group14_syllabus_text",
        placeholder="Binary search\nBinary search tree\nRound robin scheduling",
        height=140,
    )
    plan = study_plan()
    if not plan:
        st.info("Enter a few syllabus topics to build your coverage and revision plan.")
        return
    covered = sum(item["evidence"] != [] for item in plan)
    st.progress(covered / len(plan), text=f"{covered} of {len(plan)} topics found in your notes")
    analysis = PYQAnalyzer().analyze_chunks(st.session_state.group14_pyq)
    if analysis.detected_questions_count:
        st.write(f"Past papers: {analysis.detected_questions_count} detected questions")
        if analysis.marks_pattern:
            st.write("Observed marks pattern:", analysis.marks_pattern)
    for item in plan:
        label = "Needs material" if not item["evidence"] else "Ready to practice"
        with st.expander(f"{item['topic']} · {label} · priority {item['priority']}"):
            st.write(item["reason"])
            for source in item["evidence"]:
                st.caption(f"{source['source']} · {source['location']}")
                st.write(source["excerpt"])
            if not item["evidence"]:
                st.write("Add notes that cover this topic, or check whether the syllabus uses different wording.")
    focus = adaptive_focus(plan)
    if focus and st.button(f"Practice next: {focus}"):
        st.session_state.group14_next_focus = focus
        st.success(f"Quiz topic set to {focus}. Open the MCQ quiz tab and generate a new quiz.")


def main() -> None:
    initialize()
    render_header()
    quiz_report = st.session_state.get("group14_quiz_report")
    render_overview(
        len(st.session_state.group14_study),
        len(st.session_state.group14_pyq),
        quiz_report[0]["score"] if quiz_report else None,
    )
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
                st.session_state.group14_history = []
                st.success("Demo notes loaded.")
            except Exception as exc:
                st.error(f"Could not load demo notes: {exc}")
        st.caption(f"{len(st.session_state.group14_study)} study chunks · {len(st.session_state.group14_pyq)} past-paper chunks")

    search_tab, paper_tab, quiz_tab, plan_tab = st.tabs(
        ["Ask", "Question paper", "MCQ quiz", "Study plan"]
    )
    with search_tab:
        render_search()
    with paper_tab:
        render_paper()
    with quiz_tab:
        render_quiz()
    with plan_tab:
        render_study_plan()


if __name__ == "__main__":
    main()
