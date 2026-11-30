"""Check the distinctive study workflow with real provenance and quiz signals."""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "Extra"))
sys.path.insert(0, str(ROOT / "Integrated App"))

from features import adaptive_focus, coverage_report, revision_plan, syllabus_topics  # noqa: E402
from bridge import prepare_upload  # noqa: E402


def test_coverage_and_adaptive_revision():
    _, chunks = prepare_upload(
        "notes.txt", b"Binary search halves a sorted array.\nRound robin scheduling uses a time quantum."
    )
    topics = syllabus_topics("1. Binary search\n2. Round robin scheduling\n3. Graph traversal")
    coverage = coverage_report(topics, chunks)
    assert [item["covered"] for item in coverage] == [True, True, False]
    assert coverage[0]["evidence"][0]["source"] == "notes.txt"
    plan = revision_plan(coverage, [("Binary search", 3)], [
        {"topic": "Binary search", "is_correct": False},
    ])
    assert plan[0]["topic"] == "Binary search"
    assert adaptive_focus(plan) == "Binary search"
    assert "quiz accuracy 0/1" in plan[0]["reason"]
