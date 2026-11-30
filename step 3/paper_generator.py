"""Step 3 — Standalone Question Paper, PYQ Mock & Answer Key Generator.

Uses the current `google-genai` Interactions API (`gemini-4-hydrogen` default)
with Pydantic structured outputs, plus a deterministic offline fallback mode
when no GEMINI_API_KEY is configured.
"""

from __future__ import annotations

import json
import os
import re
import uuid
from typing import Sequence

from pydantic import BaseModel, Field

from models import (
    GeneratedPaper,
    MarkingPoint,
    PaperConfig,
    PaperSection,
    PYQAnalysis,
    QuestionItem,
    StudyChunk,
    get_default_blueprint,
)


class _LLMPaperPayload(BaseModel):
    general_instructions: list[str] = Field(
        description="4-6 clear university exam instructions for students."
    )
    sections: list[PaperSection] = Field(
        description="All configured sections with exact question counts and marks."
    )


class StandalonePaperGenerator:
    """Self-contained Question Paper Generator for Step 3."""

    SYSTEM_INSTRUCTION = (
        "You are an expert university professor and exam-board paper setter. "
        "Generate rigorous, unambiguous, well-balanced academic examination questions strictly grounded "
        "in the provided course study material excerpts. Every question MUST cite its exact `source_doc` "
        "and `source_page` from the provided excerpts, include a thorough `model_answer`, key technical terms, "
        "and a `marking_rubric` whose point values sum exactly to the question's allocated marks."
    )

    def __init__(
        self,
        api_key: str | None = None,
        model: str = "gemini-3.5-flash-lite",
    ) -> None:
        self.api_key = (api_key or os.getenv("GEMINI_API_KEY", "")).strip()
        self.model = model

    @property
    def is_llm_configured(self) -> bool:
        return bool(self.api_key and self.api_key != "your_gemini_api_key_here")

    def _call_gemini_structured(self, prompt: str) -> _LLMPaperPayload:
        from google import genai

        client = genai.Client(api_key=self.api_key)
        interaction = client.interactions.create(
            model=self.model,
            system_instruction=self.SYSTEM_INSTRUCTION,
            input=prompt,
            generation_config={"max_output_tokens": 6144},
            response_format={
                "type": "text",
                "mime_type": "application/json",
                "schema": _LLMPaperPayload.model_json_schema(),
            },
        )
        raw = (interaction.output_text or "").strip()
        fence = re.search(r"```(?:json)?\s*([\s\S]*?)```", raw)
        cleaned = fence.group(1).strip() if fence else raw
        json.loads(cleaned)
        return _LLMPaperPayload.model_validate_json(cleaned)

    def _select_chunks(
        self,
        study_chunks: Sequence[StudyChunk],
        config: PaperConfig,
        pyq_analysis: PYQAnalysis | None = None,
        max_chunks: int = 18,
    ) -> list[StudyChunk]:
        if not study_chunks:
            return []
        keywords = set(t.lower() for t in config.focus_topics)
        if config.pyq_guided and pyq_analysis:
            keywords.update(t.lower() for t, _ in pyq_analysis.top_recurring_topics[:8])

        if keywords:
            scored = []
            for ch in study_chunks:
                low = ch.text.lower()
                hits = sum(1 for kw in keywords if kw in low)
                scored.append((hits, ch))
            scored.sort(key=lambda x: x[0], reverse=True)
            if scored[0][0] > 0:
                return [c for _, c in scored[:max_chunks]]

        if len(study_chunks) <= max_chunks:
            return list(study_chunks)
        step = max(1, len(study_chunks) // max_chunks)
        return list(study_chunks)[::step][:max_chunks]

    def _build_prompt(
        self,
        config: PaperConfig,
        chunks: Sequence[StudyChunk],
        pyq_analysis: PYQAnalysis | None = None,
    ) -> str:
        section_specs = []
        q_start = 1
        for sec in config.sections:
            q_end = q_start + sec.num_questions - 1
            choice_note = (
                "Include an internal 'OR' alternative question in `or_alternative` for every question."
                if sec.has_internal_choice
                else "Leave `or_alternative` as empty string."
            )
            section_specs.append(
                f"- {sec.title}: {sec.num_questions} questions (Q{q_start}..Q{q_end}), "
                f"{sec.marks_per_question} marks each (subtotal {sec.section_marks} marks), "
                f"style: {sec.question_type}. {choice_note}"
            )
            q_start = q_end + 1

        context_blocks = [
            f"[Doc: {c.doc_name} | Location: {c.source_location or f'page {c.page_number}'} | Section: {c.section_heading}]\n{c.text}"
            for c in chunks
        ]

        pyq_block = ""
        if config.pyq_guided and pyq_analysis and pyq_analysis.detected_questions_count > 0:
            top_topics = ", ".join(
                f"{t} (freq={f})" for t, f in pyq_analysis.top_recurring_topics[:8]
            )
            sample_qs = "\n".join(f"  * {q}" for q in pyq_analysis.sample_questions[:8])
            pyq_block = (
                "\n\nPREVIOUS YEAR QUESTION PAPER (PYQ) INTELLIGENCE:\n"
                f"- Recurring High-Weightage Topics: {top_topics}\n"
                f"- Historical Marks Pattern: {pyq_analysis.marks_pattern}\n"
                f"- Sample Past Questions (match rigor & style, create fresh variations):\n{sample_qs}\n"
            )

        focus_note = (
            f"Prioritize these topics: {', '.join(config.focus_topics)}."
            if config.focus_topics
            else "Ensure balanced coverage across all provided units and documents."
        )

        return (
            f"Generate a complete university {config.exam_type} examination paper for:\n"
            f"- Course: {config.course_title} ({config.course_code})\n"
            f"- Institution: {config.institution}\n"
            f"- Duration: {config.duration_minutes} minutes | Total Marks: {config.total_marks}\n"
            f"- Difficulty Target: Easy {config.difficulty.easy_pct}%, "
            f"Medium {config.difficulty.medium_pct}%, Hard {config.difficulty.hard_pct}%\n"
            f"- Topic Coverage: {focus_note}\n\n"
            f"EXACT SECTION BLUEPRINT:\n"
            + "\n".join(section_specs)
            + pyq_block
            + "\n\nCOURSE STUDY MATERIAL EXCERPTS:\n"
            + "\n\n".join(context_blocks)
        )

    def _offline_fallback(
        self,
        config: PaperConfig,
        chunks: Sequence[StudyChunk],
        pyq_analysis: PYQAnalysis | None,
    ) -> GeneratedPaper:
        sections_out: list[PaperSection] = []
        q_counter = 1
        chunk_list = list(chunks)

        total_qs = sum(s.num_questions for s in config.sections)
        n_easy = round(total_qs * config.difficulty.easy_pct / 100)
        n_hard = round(total_qs * config.difficulty.hard_pct / 100)
        n_med = max(0, total_qs - n_easy - n_hard)
        diff_pool = (["Easy"] * n_easy) + (["Medium"] * n_med) + (["Hard"] * n_hard)
        while len(diff_pool) < total_qs:
            diff_pool.append("Medium")

        bloom_map = {"Easy": "Remember", "Medium": "Apply", "Hard": "Analyze"}
        templates = {
            "Easy": "Define and explain the core concepts of {topic} as covered in {heading}.",
            "Medium": "Analyze how {topic} operates in {heading}, illustrating with key rules or examples.",
            "Hard": "Critically evaluate {topic} within {heading}, comparing trade-offs and design implications.",
        }

        for sec in config.sections:
            sec_qs: list[QuestionItem] = []
            for _ in range(sec.num_questions):
                ch = chunk_list[(q_counter - 1) % len(chunk_list)]
                alt_ch = chunk_list[q_counter % len(chunk_list)]
                diff = diff_pool[(q_counter - 1) % len(diff_pool)]
                topic = (ch.topics[0] if ch.topics else ch.section_heading) or "Core Concepts"
                heading = ch.section_heading or ch.doc_name

                or_alt = ""
                if sec.has_internal_choice:
                    alt_topic = (alt_ch.topics[0] if alt_ch.topics else alt_ch.section_heading) or "Key Mechanisms"
                    or_alt = (
                        f"Explain and contrast the mechanisms behind {alt_topic} "
                        f"in {alt_ch.section_heading or alt_ch.doc_name}."
                    )

                marks = sec.marks_per_question
                p1 = round(marks * 0.4, 1)
                p2 = round(marks * 0.4, 1)
                p3 = round(marks - p1 - p2, 1)

                sec_qs.append(
                    QuestionItem(
                        q_number=f"Q{q_counter}",
                        question_text=templates[diff].format(topic=topic, heading=heading),
                        marks=marks,
                        difficulty=diff,  # type: ignore[arg-type]
                        bloom_level=bloom_map[diff],  # type: ignore[arg-type]
                        topic=topic,
                        source_doc=ch.doc_name,
                        source_page=ch.page_number,
                        source_location=ch.source_location or f"page {ch.page_number}",
                        or_alternative=or_alt,
                        model_answer=f"Grounded Reference ({ch.citation}): {ch.text}",
                        key_terms=ch.topics[:4],
                        marking_rubric=[
                            MarkingPoint(criterion="Core definition & conceptual accuracy", marks=p1),
                            MarkingPoint(criterion="Structured derivation / mechanism explanation", marks=p2),
                            MarkingPoint(criterion="Examples, complexity/properties & clarity", marks=p3),
                        ],
                    )
                )
                q_counter += 1

            choice_note = (
                "Attempt either part where 'OR' is provided."
                if sec.has_internal_choice
                else "All questions in this section are compulsory."
            )
            sections_out.append(
                PaperSection(
                    title=sec.title,
                    instructions=f"{choice_note} Each question carries {sec.marks_per_question} marks.",
                    marks_per_question=sec.marks_per_question,
                    questions=sec_qs,
                )
            )

        return GeneratedPaper(
            paper_id=f"PAPER-{uuid.uuid4().hex[:8].upper()}",
            exam_type=config.exam_type,
            course_title=config.course_title,
            course_code=config.course_code,
            institution=config.institution,
            duration_minutes=config.duration_minutes,
            total_marks=config.total_marks,
            general_instructions=[
                f"Answer all sections within {config.duration_minutes} minutes.",
                "Figures to the right indicate full marks.",
                "Support your answers with neat diagrams, equations, or complexity analysis wherever applicable.",
                "Offline template mode used — provide GEMINI_API_KEY for full Gemini 4 authored exam papers.",
            ],
            sections=sections_out,
            pyq_aligned=bool(config.pyq_guided and pyq_analysis and pyq_analysis.detected_questions_count > 0),
            used_fallback=True,
        )

    def generate(
        self,
        config: PaperConfig,
        study_chunks: Sequence[StudyChunk],
        pyq_analysis: PYQAnalysis | None = None,
    ) -> GeneratedPaper:
        if not config.sections:
            dur, default_secs = get_default_blueprint(config.exam_type)
            config.duration_minutes = dur
            config.sections = default_secs

        selected = self._select_chunks(study_chunks, config, pyq_analysis)
        if not selected:
            raise ValueError("No study material chunks provided. Upload PDFs or load sample notes first.")

        if not self.is_llm_configured:
            return self._offline_fallback(config, selected, pyq_analysis)

        prompt = self._build_prompt(config, selected, pyq_analysis)
        payload = self._call_gemini_structured(prompt)
        computed_marks = sum(sec.total_marks for sec in payload.sections) or config.total_marks

        return GeneratedPaper(
            paper_id=f"PAPER-{uuid.uuid4().hex[:8].upper()}",
            exam_type=config.exam_type,
            course_title=config.course_title,
            course_code=config.course_code,
            institution=config.institution,
            duration_minutes=config.duration_minutes,
            total_marks=computed_marks,
            general_instructions=payload.general_instructions,
            sections=payload.sections,
            pyq_aligned=bool(config.pyq_guided and pyq_analysis and pyq_analysis.detected_questions_count > 0),
            used_fallback=False,
        )
