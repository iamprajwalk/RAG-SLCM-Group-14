
import os
import json
from google import genai
from google.genai import types

def generate_mcqs(text, num_questions=5):
    client = genai.Client(
        api_key=os.environ["GEMINI_API_KEY"]
    )

    prompt = f"""
    Generate exactly {num_questions} MCQs
    based ONLY on the study material below.

    Each MCQ must contain:
    - question
    - options: A, B, C, D
    - correct_answer: A, B, C, or D
    - topic: Use a broad topic name.
        Questions about the same concept must have
        the same topic name.
        Example: Use "Cache Memory" instead of
        "Cache Memory Definition" or
        "Cache Memory Location".
    - explanation

    Study material:
    {text}
    """

    response = client.models.generate_content(
        model="gemini-3.5-flash-lite",
        contents=prompt,
        config=types.GenerateContentConfig(
            response_mime_type="application/json"
        )
    )

    return json.loads(response.text)
