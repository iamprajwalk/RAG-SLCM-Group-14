"""Step 3 — Standalone PYQ (Previous Year Question Paper) Analyzer.

Extracts question patterns, marks distributions, recurring high-weightage topics,
section structures, and Bloom's taxonomy profiles from uploaded PYQ documents.
"""

from __future__ import annotations

import re
from collections import Counter
from typing import Sequence

from models import PYQAnalysis, StudyChunk


STOPWORDS = frozenset({
    "the", "and", "for", "that", "this", "with", "from", "are", "was", "were",
    "have", "has", "had", "not", "but", "can", "will", "into", "their", "they",
    "them", "which", "when", "where", "what", "who", "how", "why", "also", "more",
    "most", "such", "than", "then", "there", "these", "those", "been", "being",
    "each", "other", "some", "only", "very", "used", "using", "uses", "use",
    "explain", "define", "state", "compare", "discuss", "describe", "marks",
    "section", "question", "questions", "answer", "short", "long", "example",
})

BLOOM_VERBS: dict[str, tuple[str, ...]] = {
    "Remember": ("define", "state", "list", "name", "identify", "recall", "what is"),
    "Understand": ("explain", "describe", "discuss", "distinguish", "summarize", "illustrate", "why"),
    "Apply": ("solve", "calculate", "compute", "apply", "demonstrate", "trace", "implement"),
    "Analyze": ("compare", "contrast", "analyze", "differentiate", "examine", "evaluate complexity"),
    "Evaluate": ("evaluate", "justify", "critique", "assess", "prove", "verify"),
    "Create": ("design", "construct", "formulate", "propose", "develop", "architect"),
}


def extract_topics(text: str, top_n: int = 10) -> list[str]:
    """Extract salient academic topics using unigrams and bigrams."""
    tokens = re.findall(r"[A-Za-z][A-Za-z0-9\-]{2,}", text.lower())
    filtered = [t for t in tokens if t not in STOPWORDS and not t.isdigit()]
    if not filtered:
        return []

    uni = Counter(filtered)
    bi = Counter(
        f"{filtered[i]} {filtered[i + 1]}"
        for i in range(len(filtered) - 1)
        if filtered[i] != filtered[i + 1]
    )

    scored: list[tuple[str, float]] = []
    for phrase, cnt in bi.most_common(top_n * 2):
        if cnt >= 2:
            scored.append((phrase.title(), cnt * 2.2))
    for word, cnt in uni.most_common(top_n * 2):
        if len(word) >= 4:
            scored.append((word.title(), float(cnt)))

    scored.sort(key=lambda x: x[1], reverse=True)
    seen: set[str] = set()
    topics: list[str] = []
    for label, _ in scored:
        key = label.lower()
        if key not in seen and not any(key in s for s in seen):
            seen.add(key)
            topics.append(label)
        if len(topics) >= top_n:
            break
    return topics


class PYQAnalyzer:
    """Analyzes previous-year exam papers to guide realistic mock paper generation."""

    QUESTION_LINE_RE = re.compile(
        r"^(?:Q\.?\s*\d+[\.\):]?|\d+[\.\)])\s+(.+)$", re.IGNORECASE
    )
    MARKS_RE = re.compile(
        r"[\[\(]\s*(\d+)\s*(?:marks?|m)\s*[\]\)]", re.IGNORECASE
    )
    SECTION_RE = re.compile(
        r"^(SECTION\s+[A-Z0-9].{0,90})$", re.IGNORECASE
    )

    def analyze_chunks(self, pyq_chunks: Sequence[StudyChunk]) -> PYQAnalysis:
        """Analyze a collection of PYQ StudyChunks."""
        if not pyq_chunks:
            return PYQAnalysis()

        pyq_files = sorted({c.doc_name for c in pyq_chunks})
        full_text = "\n".join(c.text for c in pyq_chunks)
        lines = [ln.strip() for ln in full_text.splitlines() if ln.strip()]

        questions: list[str] = []
        marks_counter: Counter[str] = Counter()
        bloom_counter: Counter[str] = Counter()
        sections: list[str] = []

        for line in lines:
            sec_m = self.SECTION_RE.match(line)
            if sec_m and sec_m.group(1) not in sections:
                sections.append(sec_m.group(1))

            q_m = self.QUESTION_LINE_RE.match(line)
            if q_m:
                q_body = line.strip()
                questions.append(q_body)
                for m_match in self.MARKS_RE.findall(q_body):
                    marks_counter[f"{m_match} Marks"] += 1
                bloom_counter[self._classify_bloom(q_body)] += 1

        if not questions:
            inline_qs = re.findall(r"(Q\d+\.?\s+[^Q\n]{15,240})", full_text)
            for q in inline_qs:
                questions.append(q.strip())
                for m_match in self.MARKS_RE.findall(q):
                    marks_counter[f"{m_match} Marks"] += 1
                bloom_counter[self._classify_bloom(q)] += 1

        topic_text = "\n".join(questions) if questions else full_text
        raw_topics = extract_topics(topic_text, top_n=12)
        lower_corpus = topic_text.lower()
        topic_freq: list[tuple[str, int]] = []
        for topic in raw_topics:
            freq = max(1, lower_corpus.count(topic.lower()))
            topic_freq.append((topic, freq))
        topic_freq.sort(key=lambda x: x[1], reverse=True)

        return PYQAnalysis(
            pyq_files=pyq_files,
            detected_questions_count=len(questions),
            marks_pattern=dict(marks_counter.most_common()),
            top_recurring_topics=topic_freq[:10],
            bloom_distribution=dict(bloom_counter.most_common()),
            section_summary=sections[:8],
            sample_questions=questions[:12],
        )

    @staticmethod
    def _classify_bloom(question_text: str) -> str:
        lower = question_text.lower()
        for level, verbs in BLOOM_VERBS.items():
            if any(v in lower for v in verbs):
                return level
        return "Understand"
