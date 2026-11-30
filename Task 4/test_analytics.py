
from quiz_analytics import (
    evaluate_quiz,
    identify_weak_topics,
    recommend_revision
)

questions = [
    {
        "question": "Where is cache memory located?",
        "correct_answer": "B",
        "topic": "Cache Memory",
        "explanation": "Between CPU and main memory."
    },
    {
        "question": "What does RAM stand for?",
        "correct_answer": "A",
        "topic": "RAM",
        "explanation": "Random Access Memory."
    },
    {
        "question": "Is RAM volatile?",
        "correct_answer": "C",
        "topic": "RAM",
        "explanation": "RAM loses data when power is removed."
    }
]

user_answers = {
    0: "B",
    1: "D",
    2: "A"
}

evaluation = evaluate_quiz(questions, user_answers)

print("Score:", evaluation["score"], "%")

topic_performance = identify_weak_topics(evaluation["results"])

print("\nTopic Performance:")
for topic, data in topic_performance.items():
    print(topic, ":", data["accuracy"], "% -", data["status"])

recommendations = recommend_revision(topic_performance)
print("Recommendations:", recommendations)
