
from mcq_generator import generate_mcqs
from quiz_analytics import (
    evaluate_quiz,
    identify_weak_topics,
    recommend_revision
)

text = """
Cache memory is a small, high-speed memory
located between the CPU and main memory.
It stores frequently accessed data to reduce
memory access time.
"""

questions = generate_mcqs(text, 3)

user_answers = {}

for i, q in enumerate(questions):
    print("\nQuestion", i + 1)
    print(q["question"])
    print("Topic:", q["topic"])

    for option, value in q["options"].items():
        print(option, ":", value)

    answer = input("Your answer (A/B/C/D): ").strip().upper()

    user_answers[i] = answer

evaluation = evaluate_quiz(questions, user_answers)

print("\nYour Score:", round(evaluation["score"], 2), "%")

topic_performance = identify_weak_topics(evaluation["results"])

print("\nTopic Performance:")
for topic, data in topic_performance.items():
    print(topic, ":", data["accuracy"], "% -", data["status"])

recommendations = recommend_revision(topic_performance)

print("\nRevision Recommendations:")
for recommendation in recommendations:
    print("-", recommendation)

print("\nAnswer Review:")
for result in evaluation["results"]:
    print(result["question"])
    print("Your answer:", result["user_answer"])
    print("Correct answer:", result["correct_answer"])
    print("Explanation:", result["explanation"])
    print()
