# Task 4 – MCQ Generation and Analytics

## Overview
This module generates multiple-choice questions from study material using the Gemini API and analyzes student quiz performance.

## Features
- AI-powered MCQ generation with four options
- Automatic quiz scoring
- Topic-wise performance analysis
- Weak-topic identification
- Personalized revision recommendations
- Correct answer explanations

## Technologies
- Python
- Google Gemini API (`google-genai`)

## Files
- `mcq_generator.py` – Generates MCQs from study material.
- `quiz_analytics.py` – Evaluates quizzes and identifies weak topics.
- `test_mcq.py` – Tests MCQ generation.
- `test_analytics.py` – Tests quiz analytics.
- `test_complete.py` – Demonstrates the complete quiz workflow.

## Installation
```bash
python3 -m pip install -r requirements.txt
```

## Configuration
Set the Gemini API key as an environment variable:

```bash
export GEMINI_API_KEY="your_api_key"
```

Never commit your actual API key to GitHub.

## Run
```bash
python3 test_complete.py
```

The program generates MCQs, accepts answers through the terminal, calculates the score, and displays topic-wise performance and revision recommendations.

## Integration
The `generate_mcqs(text, num_questions=5)` function accepts extracted or retrieved study material as a string.

The analytics functions accept generated questions and student responses. They can be called by the main Streamlit application without using the terminal interface.

## Current Limitations
- Quiz interaction is currently terminal-based.
- PDF text extraction is handled by the document-processing module.
- Performance recommendations are rule-based.
- Topic accuracy is based on the attempted questions and may be unreliable with very small quizzes.
