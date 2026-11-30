"""Offline study insights built from uploaded content and quiz results.

These functions do not call an LLM or change the original task modules.
"""

from __future__ import annotations

import re
from collections import Counter
from typing import Iterable


def syllabus_topics(text: str) -> list[str]:
    """Read one topic per line, allowing numbered or bulleted syllabus lines."""
    topics: list[str] = []
    seen: set[str] = set()
    for raw in text.splitlines():
        topic = re.sub(r"^\s*(?:[-*•]|(?:unit|module)\s*\d+\s*[:.\-]?|\d+[.)])\s*", "", raw, flags=re.I)
        topic = re.sub(r"\s+", " ", topic).strip(" :-\t")
        if 3 <= len(topic) <= 100 and topic.casefold() not in seen:
            seen.add(topic.casefold())
            topics.append(topic)
    return topics


def coverage_report(topics: Iterable[str], chunks: Iterable[object]) -> list[dict]:
    """Show whether each syllabus topic has exact phrase evidence in study notes."""
    material = list(chunks)
    report: list[dict] = []
    for topic in topics:
        phrase = re.sub(r"\s+", " ", topic).strip().casefold()
        if not phrase:
            continue
        evidence = []
        for chunk in material:
            content = re.sub(r"\s+", " ", str(chunk.text)).casefold()
            if phrase in content:
                evidence.append({
                    "source": chunk.doc_name,
                    "location": chunk.source_location or f"page {chunk.page_number}",
                    "excerpt": str(chunk.text)[:300],
                })
        report.append({"topic": topic, "covered": bool(evidence), "evidence": evidence[:3]})
    return report


def revision_plan(coverage: list[dict], pyq_topics: Iterable[tuple[str, int]],
                  quiz_results: Iterable[dict]) -> list[dict]:
    """Rank weak or uncovered topics, with PYQ frequency as an exam signal."""
    weights = {name.casefold(): count for name, count in pyq_topics}
    attempts: dict[str, Counter] = {}
    for result in quiz_results:
        name = str(result.get("topic") or "General")
        attempts.setdefault(name.casefold(), Counter())["total"] += 1
        attempts[name.casefold()]["correct"] += bool(result.get("is_correct"))

    items = []
    for item in coverage:
        topic = item["topic"]
        key = topic.casefold()
        matching = [v for name, v in attempts.items() if key in name or name in key]
        total = sum(value["total"] for value in matching)
        correct = sum(value["correct"] for value in matching)
        frequency = max((count for name, count in weights.items()
                         if key in name or name in key), default=0)
        score = (3 if not item["covered"] else 0) + min(frequency, 3)
        if total:
            score += 3 if correct / total < .6 else 1 if correct / total < .8 else 0
        reason = []
        if not item["covered"]:
            reason.append("missing from uploaded notes")
        if frequency:
            reason.append(f"seen {frequency} time(s) in past papers")
        if total:
            reason.append(f"quiz accuracy {correct}/{total}")
        items.append({"topic": topic, "priority": score, "reason": "; ".join(reason) or "covered in notes",
                      "evidence": item["evidence"], "quiz_total": total})
    return sorted(items, key=lambda value: (-value["priority"], value["topic"].casefold()))


def adaptive_focus(plan: list[dict]) -> str:
    """Choose the highest priority topic that has material for question generation."""
    return next((item["topic"] for item in plan if item["evidence"]), "")
