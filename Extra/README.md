# Extra study features

This folder contains offline syllabus coverage and adaptive revision logic. It does not modify Tasks 1–4. `features.py` parses a syllabus topic list, checks for exact phrase evidence in uploaded study chunks, and ranks topics using coverage, past-paper frequency, and quiz results. The integrated app displays the evidence and offers a follow-up quiz on the highest-priority covered topic.

Coverage is a literal text check, so a topic may appear under different wording and still be reported as missing. Past-paper frequencies are heuristics from Step 3's analyzer, not a prediction of exam questions. Review the source excerpts before relying on the plan.
