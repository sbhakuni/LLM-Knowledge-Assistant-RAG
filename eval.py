"""Measure retrieval quality: is the expected doc in the top-k chunks for each question?"""
import json
import sys

from config import MAX_DISTANCE, TOP_K
from rag import is_relevant, search


def main():
    hybrid = "--vector-only" not in sys.argv
    print(f"Mode: {'hybrid' if hybrid else 'vector only'}\n")
    cases = json.load(open("eval/questions.json"))
    passed, reciprocal, wrongly_refused = 0, 0.0, 0
    for c in cases:
        hits = search(c["question"], hybrid=hybrid)
        sources = [h["source"] for h in hits]
        wrongly_refused += not is_relevant(hits)
        rank = sources.index(c["expected_source"]) + 1 if c["expected_source"] in sources else None
        passed += rank is not None
        reciprocal += 1 / rank if rank else 0
        print(f"{'PASS' if rank else 'FAIL'}  rank={rank}  {c['question']}")
    recall, mrr = passed / len(cases), reciprocal / len(cases)
    print(f"\nRecall@{TOP_K}: {recall:.0%}   MRR: {mrr:.2f}   ({passed}/{len(cases)})")

    out_of_scope = json.load(open("eval/out_of_scope.json"))
    refused = sum(not is_relevant(search(q, hybrid=hybrid)) for q in out_of_scope)
    print(f"Refusal (distance > {MAX_DISTANCE}): {refused}/{len(out_of_scope)} out-of-scope questions refused, "
          f"{wrongly_refused}/{len(cases)} in-scope questions wrongly refused")
    ok = passed == len(cases) and refused == len(out_of_scope) and wrongly_refused == 0
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
