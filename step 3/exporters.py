"""Step 3 — Standalone Question Paper & Answer Key Exporters (PDF, Markdown, JSON)."""

from __future__ import annotations

import io
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_RIGHT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.platypus import (
    HRFlowable,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

from models import GeneratedPaper


class PaperExporter:
    """Exports GeneratedPaper objects to PDF bytes, Markdown, or JSON."""

    @staticmethod
    def to_markdown(paper: GeneratedPaper, include_answers: bool = False) -> str:
        lines: list[str] = [
            f"# {paper.institution}",
            f"## {paper.exam_type} Examination — {paper.course_title} ({paper.course_code})",
            f"**Paper ID:** `{paper.paper_id}` | **Time:** {paper.duration_minutes} Minutes | **Max Marks:** {paper.total_marks}",
            "",
            "### General Instructions",
        ]
        for idx, inst in enumerate(paper.general_instructions, start=1):
            lines.append(f"{idx}. {inst}")
        lines.append("\n---\n")

        for sec in paper.sections:
            lines.append(f"## {sec.title} ({sec.total_marks} Marks)")
            lines.append(f"*{sec.instructions}*\n")
            for q in sec.questions:
                lines.append(
                    f"**{q.q_number}.** {q.question_text} **[{q.marks} Marks]**  "
                )
                lines.append(
                    f"*Topic: {q.topic} | Difficulty: {q.difficulty} | Bloom: {q.bloom_level}*"
                )
                if q.or_alternative:
                    lines.append(f"\n> **OR**\n> {q.or_alternative}")
                if include_answers:
                    lines.append(f"\n**Model Answer** *(Source: {q.source_doc}, {q.source_location or f'page {q.source_page}'})*:")
                    lines.append(q.model_answer)
                    if q.key_terms:
                        lines.append(f"- **Key Terms:** {', '.join(q.key_terms)}")
                    if q.marking_rubric:
                        lines.append("- **Marking Scheme:**")
                        for pt in q.marking_rubric:
                            lines.append(f"  - {pt.criterion} — **{pt.marks}M**")
                lines.append("")

        return "\n".join(lines)

    @staticmethod
    def to_json(paper: GeneratedPaper) -> str:
        return paper.model_dump_json(indent=2)

    @staticmethod
    def to_pdf_bytes(paper: GeneratedPaper, include_answers: bool = False) -> bytes:
        """Render a print-ready University Exam Paper (or Answer Key) PDF."""
        buf = io.BytesIO()
        doc = SimpleDocTemplate(
            buf,
            pagesize=A4,
            leftMargin=0.7 * inch,
            rightMargin=0.7 * inch,
            topMargin=0.65 * inch,
            bottomMargin=0.65 * inch,
        )

        styles = getSampleStyleSheet()
        inst_style = ParagraphStyle(
            "InstHeader",
            parent=styles["Heading1"],
            alignment=TA_CENTER,
            fontSize=14,
            textColor=colors.HexColor("#102A43"),
            spaceAfter=3,
        )
        sub_style = ParagraphStyle(
            "ExamTitle",
            parent=styles["Heading2"],
            alignment=TA_CENTER,
            fontSize=11.5,
            textColor=colors.HexColor("#243B53"),
            spaceAfter=6,
        )
        sec_style = ParagraphStyle(
            "SectionHdr",
            parent=styles["Heading3"],
            fontSize=11,
            textColor=colors.HexColor("#0B4F6C"),
            spaceBefore=12,
            spaceAfter=3,
        )
        meta_style = ParagraphStyle(
            "MetaLine",
            parent=styles["BodyText"],
            fontSize=8.5,
            textColor=colors.HexColor("#486581"),
            spaceAfter=4,
        )
        body_style = ParagraphStyle(
            "QBody",
            parent=styles["BodyText"],
            fontSize=10,
            leading=14,
            spaceAfter=4,
        )
        ans_style = ParagraphStyle(
            "AnsBody",
            parent=styles["BodyText"],
            fontSize=9.2,
            leading=13,
            leftIndent=14,
            textColor=colors.HexColor("#1F2933"),
            spaceAfter=4,
        )
        marks_style = ParagraphStyle(
            "MarksCol",
            parent=styles["BodyText"],
            alignment=TA_RIGHT,
            fontSize=9.5,
            textColor=colors.HexColor("#102A43"),
        )

        story = []
        badge = " — ANSWER KEY & MARKING SCHEME" if include_answers else ""
        story.append(Paragraph(escape(paper.institution.upper()), inst_style))
        story.append(
            Paragraph(
                escape(f"{paper.exam_type} Examination: {paper.course_title} ({paper.course_code}){badge}"),
                sub_style,
            )
        )

        meta_table = Table(
            [
                [
                    f"Paper ID: {paper.paper_id}",
                    f"Duration: {paper.duration_minutes} Mins",
                    f"Max Marks: {paper.total_marks}",
                ]
            ],
            colWidths=[2.3 * inch, 2.3 * inch, 2.2 * inch],
        )
        meta_table.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#F0F4F8")),
                    ("TEXTCOLOR", (0, 0), (-1, -1), colors.HexColor("#102A43")),
                    ("FONTNAME", (0, 0), (-1, -1), "Helvetica-Bold"),
                    ("FONTSIZE", (0, 0), (-1, -1), 9),
                    ("ALIGN", (1, 0), (1, 0), "CENTER"),
                    ("ALIGN", (2, 0), (2, 0), "RIGHT"),
                    ("TOPPADDING", (0, 0), (-1, -1), 6),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
                    ("BOX", (0, 0), (-1, -1), 0.6, colors.HexColor("#BCCCDC")),
                ]
            )
        )
        story.append(meta_table)
        story.append(Spacer(1, 8))

        if paper.general_instructions and not include_answers:
            story.append(Paragraph("<b>General Instructions:</b>", body_style))
            for idx, inst in enumerate(paper.general_instructions, start=1):
                story.append(Paragraph(f"{idx}. {escape(inst)}", meta_style))
            story.append(HRFlowable(width="100%", thickness=0.6, color=colors.HexColor("#BCCCDC")))

        for sec in paper.sections:
            story.append(Paragraph(escape(f"{sec.title}  ({sec.total_marks} Marks)"), sec_style))
            story.append(Paragraph(f"<i>{escape(sec.instructions)}</i>", meta_style))

            for q in sec.questions:
                q_row = Table(
                    [
                        [
                            Paragraph(
                                f"<b>{escape(q.q_number)}.</b> {escape(q.question_text)}",
                                body_style,
                            ),
                            Paragraph(f"<b>[{q.marks}M]</b>", marks_style),
                        ]
                    ],
                    colWidths=[6.0 * inch, 0.8 * inch],
                )
                q_row.setStyle(
                    TableStyle(
                        [
                            ("VALIGN", (0, 0), (-1, -1), "TOP"),
                            ("LEFTPADDING", (0, 0), (-1, -1), 0),
                            ("RIGHTPADDING", (0, 0), (-1, -1), 0),
                            ("TOPPADDING", (0, 0), (-1, -1), 2),
                            ("BOTTOMPADDING", (0, 0), (-1, -1), 2),
                        ]
                    )
                )
                story.append(q_row)

                if q.or_alternative:
                    story.append(Paragraph("<b><i>— OR —</i></b>", meta_style))
                    story.append(Paragraph(escape(q.or_alternative), ans_style))

                if include_answers:
                    story.append(
                        Paragraph(
                            f"<b>Topic:</b> {escape(q.topic)} | "
                            f"<b>Difficulty:</b> {escape(q.difficulty)} | "
                            f"<b>Bloom:</b> {escape(q.bloom_level)} | "
                            f"<b>Source:</b> {escape(q.source_doc)}, {escape(q.source_location or f'page {q.source_page}')}",
                            meta_style,
                        )
                    )
                    story.append(
                        Paragraph(f"<b>Model Answer:</b> {escape(q.model_answer)}", ans_style)
                    )
                    if q.key_terms:
                        story.append(
                            Paragraph(
                                f"<b>Expected Key Terms:</b> {escape(', '.join(q.key_terms))}",
                                ans_style,
                            )
                        )
                    if q.marking_rubric:
                        rubric_str = "; ".join(
                            f"{escape(pt.criterion)} ({pt.marks}M)" for pt in q.marking_rubric
                        )
                        story.append(
                            Paragraph(f"<b>Marking Rubric:</b> {rubric_str}", ans_style)
                        )
                    story.append(Spacer(1, 4))

            story.append(Spacer(1, 6))

        doc.build(story)
        return buf.getvalue()
