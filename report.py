"""Summarise usage logs: refusal rate, unanswered questions and thumbs-down answers."""
from collections import Counter

import usage_log


def main():
    queries = usage_log.read("queries.jsonl")
    if not queries:
        print("No queries logged yet. Ask something through the API first.")
        return
    by_id = {q["id"]: q for q in queries}
    refused = [q for q in queries if q["refused"]]
    latencies = sorted(q["latency_ms"] for q in queries)

    print(f"Questions: {len(queries)}   Refused: {len(refused)} ({len(refused) / len(queries):.0%})   "
          f"Median latency: {latencies[len(latencies) // 2]} ms")

    print("\nUnanswered questions (documentation gaps):")
    for question, n in Counter(q["question"] for q in refused).most_common(10):
        print(f"  {n}x  {question}")

    ratings = usage_log.read("feedback.jsonl")
    ups = sum(r["rating"] == "up" for r in ratings)
    print(f"\nFeedback: {ups} up, {len(ratings) - ups} down")
    for r in ratings:
        if r["rating"] == "down" and r["id"] in by_id:
            q = by_id[r["id"]]
            print(f"  down  {q['question']}  (top source: {q['top_source']})")


if __name__ == "__main__":
    main()
