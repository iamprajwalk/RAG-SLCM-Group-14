"""Step 3 — Question Paper Generation: Pydantic Data Models & Exam Blueprints."""

from __future__ import annotations

from dataclasses import dataclass, field as dc_field
from datetime import datetime, timezone
from typing import Literal
from pydantic import BaseModel, Field


ExamType = Literal["Midsem", "Endsem", "PYQ Mock", "Unit Quiz", "Custom"]
DifficultyLevel = Literal["Easy", "Medium", "Hard"]
BloomLevel = Literal["Remember", "Understand", "Apply", "Analyze", "Evaluate", "Create"]


@dataclass
class StudyChunk:
    """Lightweight provenance-rich text chunk for standalone Step 3 usage."""

    doc_name: str
    page_number: int
    text: str
    section_heading: str = ""
    doc_type: str = "study_material"
    topics: list[str] = dc_field(default_factory=list)
    source_location: str = ""

    @property
    def citation(self) -> str:
        return f"[{self.doc_name}, {self.source_location or f'page {self.page_number}'}]"


class DifficultyDistribution(BaseModel):
    """Percentage split of question difficulties (sums to 100)."""

    easy_pct: int = Field(default=30, ge=0, le=100)
    medium_pct: int = Field(default=45, ge=0, le=100)
    hard_pct: int = Field(default=25, ge=0, le=100)


class SectionBlueprint(BaseModel):
    """Configurable specification for one section of a question paper."""

    title: str = Field(description="Section header, e.g. 'Section A - Short Answer'")
    question_type: str = Field(
        default="Short Answer",
        description="Type of questions: Short Answer, Analytical, Problem Solving, Long Descriptive, Case Study",
    )
    num_questions: int = Field(default=5, ge=1, le=20)
    marks_per_question: int = Field(default=2, ge=1, le=25)
    has_internal_choice: bool = Field(
        default=False,
        description="If True, each question includes an internal OR alternative.",
    )

    @property
    def section_marks(self) -> int:
        return self.num_questions * self.marks_per_question


class PaperConfig(BaseModel):
    """Full configuration for generating a question paper."""

    exam_type: ExamType = "Endsem"
    course_title: str = "Computer Science Core"
    course_code: str = "CS301"
    institution: str = "Department of Computer Science & Engineering"
    duration_minutes: int = 180
    difficulty: DifficultyDistribution = Field(default_factory=DifficultyDistribution)
    sections: list[SectionBlueprint] = Field(default_factory=list)
    focus_topics: list[str] = Field(default_factory=list)
    include_answer_key: bool = True
    include_marking_rubric: bool = True
    pyq_guided: bool = False

    @property
    def total_marks(self) -> int:
        return sum(s.section_marks for s in self.sections)


class MarkingPoint(BaseModel):
    """Single step/criterion in a marking rubric."""

    criterion: str = Field(description="What the student must state, derive, or show")
    marks: float = Field(description="Marks awarded for this criterion")


class QuestionItem(BaseModel):
    """A single generated exam question with provenance, answer key, and rubric."""

    q_number: str = Field(description="Question label such as Q1, Q2, etc.")
    question_text: str = Field(description="Full clear exam question prompt")
    marks: int = Field(description="Marks allocated to this question")
    difficulty: DifficultyLevel = Field(description="Easy, Medium, or Hard")
    bloom_level: BloomLevel = Field(description="Bloom's taxonomy cognitive level")
    topic: str = Field(description="Primary topic tested by this question")
    source_doc: str = Field(description="Exact uploaded document filename")
    source_page: int = Field(default=1, description="1-based page number in source_doc")
    source_location: str = Field(default="", description="Page, slide, paragraph, table row, or line in source_doc")
    or_alternative: str = Field(
        default="",
        description="Optional internal choice (OR) question text; empty string if none.",
    )
    model_answer: str = Field(
        default="",
        description="Comprehensive model solution grounded in the source material.",
    )
    key_terms: list[str] = Field(
        default_factory=list,
        description="Key technical terms or formulas expected in a full-credit answer.",
    )
    marking_rubric: list[MarkingPoint] = Field(
        default_factory=list,
        description="Step-by-step mark allocation summing to `marks`.",
    )


class PaperSection(BaseModel):
    """A generated section containing questions."""

    title: str
    instructions: str
    marks_per_question: int
    questions: list[QuestionItem] = Field(default_factory=list)

    @property
    def total_marks(self) -> int:
        return sum(q.marks for q in self.questions)


class GeneratedPaper(BaseModel):
    """Complete generated question paper + answer key + analytics metadata."""

    paper_id: str = ""
    exam_type: str = "Endsem"
    course_title: str = "Computer Science Core"
    course_code: str = "CS301"
    institution: str = "Department of Computer Science & Engineering"
    duration_minutes: int = 180
    total_marks: int = 70
    general_instructions: list[str] = Field(default_factory=list)
    sections: list[PaperSection] = Field(default_factory=list)
    pyq_aligned: bool = False
    used_fallback: bool = False
    created_at: str = Field(
        default_factory=lambda: datetime.now(timezone.utc).isoformat()
    )

    def difficulty_breakdown(self) -> dict[str, int]:
        counts = {"Easy": 0, "Medium": 0, "Hard": 0}
        for sec in self.sections:
            for q in sec.questions:
                counts[q.difficulty] = counts.get(q.difficulty, 0) + 1
        return counts

    def bloom_breakdown(self) -> dict[str, int]:
        counts: dict[str, int] = {}
        for sec in self.sections:
            for q in sec.questions:
                counts[q.bloom_level] = counts.get(q.bloom_level, 0) + 1
        return counts

    def topic_marks_breakdown(self) -> dict[str, int]:
        marks_map: dict[str, int] = {}
        for sec in self.sections:
            for q in sec.questions:
                marks_map[q.topic] = marks_map.get(q.topic, 0) + q.marks
        return marks_map


class PYQAnalysis(BaseModel):
    """Structured analysis of Previous Year Question Papers (PYQs)."""

    pyq_files: list[str] = Field(default_factory=list)
    detected_questions_count: int = 0
    marks_pattern: dict[str, int] = Field(default_factory=dict)
    top_recurring_topics: list[tuple[str, int]] = Field(default_factory=list)
    bloom_distribution: dict[str, int] = Field(default_factory=dict)
    section_summary: list[str] = Field(default_factory=list)
    sample_questions: list[str] = Field(default_factory=list)


def get_default_blueprint(exam_type: ExamType) -> tuple[int, list[SectionBlueprint]]:
    """Return sensible (duration_minutes, sections) presets for each exam type."""
    if exam_type == "Midsem":
        return 90, [
            SectionBlueprint(
                title="Section A - Short Conceptual Questions",
                question_type="Short Answer",
                num_questions=5,
                marks_per_question=2,
                has_internal_choice=False,
            ),
            SectionBlueprint(
                title="Section B - Analytical & Problem Solving",
                question_type="Analytical / Problem Solving",
                num_questions=4,
                marks_per_question=5,
                has_internal_choice=True,
            ),
        ]
    if exam_type == "Unit Quiz":
        return 45, [
            SectionBlueprint(
                title="Section A - Quick Concept Check",
                question_type="Short Answer",
                num_questions=5,
                marks_per_question=2,
                has_internal_choice=False,
            ),
            SectionBlueprint(
                title="Section B - Applied Short Problems",
                question_type="Application",
                num_questions=2,
                marks_per_question=5,
                has_internal_choice=False,
            ),
        ]
    return 180, [
        SectionBlueprint(
            title="Section A - Short Answer Questions",
            question_type="Short Answer",
            num_questions=5,
            marks_per_question=2,
            has_internal_choice=False,
        ),
        SectionBlueprint(
            title="Section B - Analytical & Problem Solving",
            question_type="Analytical / Problem Solving",
            num_questions=6,
            marks_per_question=5,
            has_internal_choice=False,
        ),
        SectionBlueprint(
            title="Section C - Long Descriptive & Design Questions",
            question_type="Long Descriptive / Design",
            num_questions=3,
            marks_per_question=10,
            has_internal_choice=True,
        ),
    ]
