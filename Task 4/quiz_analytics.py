
def evaluate_quiz(questions, user_answers):
    correct = 0
    results = []

    for i, q in enumerate(questions):
        answer = user_answers.get(i)
        is_correct = answer == q["correct_answer"]

        if is_correct:
            correct += 1

        results.append({
            "question": q["question"],
            "topic": q["topic"],
            "user_answer": answer,
            "correct_answer": q["correct_answer"],
            "is_correct": is_correct,
            "explanation": q["explanation"]
        })

    total = len(questions)
    score = (correct / total) * 100 if total else 0

    return {
        "correct": correct,
        "total": total,
        "score": score,
        "results": results
    }



def identify_weak_topics(results):
    topics = {}

    for result in results:
        topic = result["topic"]

        if topic not in topics:
            topics[topic] = {"correct": 0, "total": 0}

        topics[topic]["total"] += 1

        if result["is_correct"]:
            topics[topic]["correct"] += 1

    topic_performance = {}

    for topic, data in topics.items():
        accuracy = data["correct"] / data["total"] * 100

        if accuracy < 60:
            status = "Weak"
        elif accuracy < 80:
            status = "Needs Improvement"
        else:
            status = "Strong"

        topic_performance[topic] = {
            "accuracy": round(accuracy, 2),
            "status": status
        }

    return topic_performance
    return weak_topics



def recommend_revision(topic_performance):
    recommendations = []

    for topic, data in topic_performance.items():
        status = data["status"]

        if status == "Weak":
            recommendations.append(
                f"Priority revision: Study {topic} thoroughly."
            )

        elif status == "Needs Improvement":
            recommendations.append(
                f"Practice more MCQs on {topic}."
            )

    return recommendations
