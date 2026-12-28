"""Follows one real case through the files of Brain 01.2T and solves it again. See "One case, from reading to answer" in README.md.

    python example.py            the case of the README, st00546
    python example.py st00401    any other story id of brain-01.2T/stories.jsonl.gz

Python 3.10 or later, standard library only.
"""
import sys

import check_data as c


def path(result):
    return f"{result['answer']} (cost {result['cost']})"


def main():
    story = sys.argv[1] if len(sys.argv) > 1 else "st00546"
    all_stories = c.stories("brain-01.2T")
    if story not in all_stories:
        raise SystemExit(f"{story} is not in brain-01.2T/stories.jsonl.gz")
    s = all_stories[story]
    true = next(r["value"] for r in c.rows("brain-01.2T/true-relations.jsonl.gz") if r["story"] == story)
    links = {(c.number(a), c.number(b), w) for a, w, b in true["edges"]}
    solve = lambda replies: c.SOLVE(sorted(c.after_replies(s["links"], replies)), *s["question"], c.RULES)
    a, b = s["question"]
    print(f"stories.jsonl.gz         {story}: {len(s['sexes'])} people. Question: what is p{b} to p{a}?")
    print(f"readings.jsonl.gz        {len(s['links'])} links read, answer {s['reader_answer']}")
    print("true-relations.jsonl.gz  links that were read and are false:", ", ".join(f"p{x} to p{y} {w}" for x, y, w in sorted(s["links"] - links)) or "none")
    print("                         true links that were not read:", ", ".join(f"p{x} to p{y} {w}" for x, y, w in sorted(links - s["links"])) or "none")
    print("solved again             before any question:", path(solve({})))
    replies = {}
    for r in c.rows("brain-01.2T/replies.jsonl.gz"):
        if r["story"] == story and r["arm"] == "T":
            replies[frozenset(map(tuple, r["group"]))] = r["reply"]
            x, y, w = r["group"][0]
            print(f"replies.jsonl.gz         arm T, question {r['step']}: is p{x} to p{y} really {w}? Reply {'YES' if r['reply'] else 'NO'}")
            print("solved again             after the reply:", path(solve(replies)))
    if not replies:
        print("replies.jsonl.gz         arm T did not ask about this story")
    print(f"true-relations.jsonl.gz  reference answer {true['target']}")


if __name__ == "__main__":
    main()
