"""Check that the experiment records hold nothing that must stay private.

    python -B research/records/check_public.py               scan this folder
    python -B research/records/check_public.py --self-test   plant one example of each kind and expect every one to be found
    python -B research/records/check_public.py --root DIR    scan another folder

Standard library only, offline. The exit code is 1 if anything is found.
A finding prints the rule, the file and the line number, never the text itself.
    python -B research/records/check_public.py --names FILE a further check against a local list of names

The list of names is not published, not even as digests, because common first names can be guessed from them.
FILE is JSON with "project_people_lower" and "story_names", each a list of SHA-256 digests. Without it the script
says that names were not checked.
"""
import argparse
import hashlib
import json
import os
import re
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
SELF = {"check_public.py"}
MAX_BYTES = 1_000_000

KIN = ("father mother son daughter brother sister husband wife uncle aunt nephew niece grandfather grandmother "
       "grandson granddaughter father-in-law mother-in-law son-in-law daughter-in-law brother-in-law sister-in-law").split()
K = "(?:" + "|".join(sorted(KIN, key=len, reverse=True)) + ")"

BAD_NAME = re.compile(
    r"(?i)(paste-into|^message|owner-brief|paper-map|source-and-results|research-map|ergt-notes|git-option"
    r"|signature\.json$|template_pools|\.(pt|pth|ckpt|safetensors|npz|npy|pkl|sqlite3?|db|zip|gz|7z|bundle|patch|env|pem|key|tex|pdf|docx)$)")

LINE_RULES = {
    "email": re.compile(r"(?<![\w.+-])[\w.+-]{1,64}@(?!novoxpertagi\.invalid)[\w-]+\.[A-Za-z]{2,}"),
    "machine path": re.compile(
        r"(?i)(\b[a-z]:[\\/]{1,2}(?=[\w.<])|(?<![\w.])/[a-z]/(?:users|ep\d|windows|program)|/(?:home|users)/\w"
        r"|appdata|desktop[\\/]|\.venv|\\\\[a-z]+\\[a-z]+\$)"),
    "old path placeholder": re.compile(r"<(?:HOME|DESKTOP|SHARED|COORDINATION)>"),
    "token or key": re.compile(
        r"(gh[pousr]_[A-Za-z0-9]{20,}|github_pat_\w{20,}|sk-[A-Za-z0-9_-]{20,}|AKIA[0-9A-Z]{16}|hf_[A-Za-z0-9]{20,}"
        r"|xox[abp]-\w{10,}|-----BEGIN [A-Z ]*PRIVATE KEY|(?i:bearer\s+[a-z0-9._-]{20,}|(?:password|api_key|secret)\s*[=:]\s*['\"][^'\"]{6,}))"),
    "prompt to an assistant": re.compile(
        r"(?i)(paste (?:this|the following|into) |you are (?:claude|chatgpt|an? (?:ai|assistant|coding agent))"
        r"|(?:dear|hi|hello|reply to|message (?:to|for)) (?:claude|chatgpt)|\bclaude[_-]task|send this to (?:claude|chatgpt))"),
    "manuscript or review": re.compile(
        r"(?i)(manuscript|unpublished paper|response (?:letter|to (?:the )?reviewers)|rebuttal|major revision"
        r"|\bergt-(?:r1|paper)\b|reviewers?'? (?:package|archive|comment)|applied intelligence|\bR1 (?:archive|record|package|reviewer|NT3)\b|(?:trusted local|path_to_ergt_)\s*reviewer|reviewer_root)"),
    "private finding identifier": re.compile(r"(?<![\w-])(?:E0[1-9]|E1[0-9]|P-0\d|F-\d{3})(?![\w-])"),
    "private notice": re.compile(r"(?i)(do not copy|never copy|\(private\)$|\bprivate and local|local and private|stays? out of any release)"),
    "human review packet": re.compile(r"(\bG8\b|[Ll]abel guide|an adjudicator|calibration packet|review packets?)"),
    "story sentence": re.compile(
        r"(\[[A-Z][a-z]+\][^\n]{0,80}\b" + K + r"\b|\b" + K + r"\b[^\n]{0,60}\[[A-Z][a-z]+\]"
        r"|\b[A-Z][a-z]{2,}(?:'s| is the| was the| and (?:his|her))\s+" + K + r"\b|\b(?:his|her) " + K + r",? [A-Z][a-z]+"
        r"|\{[AB]\}[^\n]{0,60}\b" + K + r"\b|\b" + K + r"\b[^\n]{0,40}\{[AB]\})"),
    "word map": re.compile(r"[\"'][LT]\d{1,2}[\"']\s*:\s*[\"']" + K + r"[\"']|[\"']" + K + r"[\"']\s*:\s*[\"'][LT]\d{1,2}[\"']"),
    "non-Latin script": re.compile(r"[\u0400-\u1dff\u2e80-\uffef]"),
}
# A row of a story graph: [name, relation word, name] or [index, relation word, index].
NODE = r"(?:\d+|[\"'](?!" + K + r"[\"'])[^\"']+[\"'])"
STORY_ROW = re.compile(r"[\[(]\s*" + NODE + r"\s*,\s*[\"']" + K + r"[\"']\s*,\s*" + NODE)
WORD = re.compile(r"[A-Za-z]{3,}")


# Reviewed by hand and left in place. Every entry needs a reason; the count is printed with the result.
ALLOWED = {
    ("story row", "brain-01.1/run/run_e.py"): "invented fixture with placeholder names",
    ("story row", "brain-01.1/receipts/APP-NOTES.md"): "invented fixture with placeholder names",
    ("story row", "learn01/tests/test_parts.py"): "invented fixture",
    ("story row", "learn02/tests/test_parts.py"): "invented fixture with letters for people",
    ("story sentence", "learn02/tests/test_parts.py"): "code, not a sentence: a dictionary of rule candidates A, B and C",
    ("private notice", "learn02/PREREG.md"): "kept byte for byte so that its frozen hash can be checked",
    ("private notice", "learn02b/PREREG-B.md"): "kept byte for byte so that its frozen hash can be checked",
}


def digest(text):
    return hashlib.sha256(text.encode()).hexdigest()


def names(path):
    if path is None:
        return {"project_people_lower": [], "story_names": []}
    return json.loads(Path(path).read_text(encoding="utf-8"))


def scan(root, pool):
    """Yield (rule, relative path, line number). Line 0 means the file as a whole."""
    person, story = set(pool["project_people_lower"]), set(pool["story_names"])
    cache = {}
    for path in sorted(Path(root).rglob("*")):
        rel = path.relative_to(root).as_posix()
        if path.is_dir() or "__pycache__" in rel or rel in SELF:
            continue
        if BAD_NAME.search(path.name):
            yield "forbidden file", rel, 0
        if path.stat().st_size > MAX_BYTES:
            yield "larger than 1 MB", rel, 0
        raw = path.read_bytes()
        if b"\0" in raw[:4096]:
            yield "binary file", rel, 0
            continue
        try:
            text = raw.decode("utf-8")
        except UnicodeDecodeError:
            yield "not UTF-8", rel, 0
            continue
        for number, line in enumerate(text.splitlines(), 1):
            for rule, pattern in LINE_RULES.items():
                if pattern.search(line):
                    yield rule, rel, number
            if STORY_ROW.search(line):
                yield "story row", rel, number
            for word in set(WORD.findall(line.replace("Don't", ""))):
                if word not in cache:
                    cache[word] = ("project person" if digest(word.lower()) in person else
                                   "story name" if word[0].isupper() and digest(word) in story else None)
                if cache[word]:
                    yield cache[word], rel, number


def self_test():
    """Plant invented examples, one per rule. Every rule must fire, and a clean file must stay silent."""
    join = "".join
    pool = {"project_people_lower": [digest("zorvath")], "story_names": [digest("Quillon")]}
    planted = {
        "email": "someone@" + "example.org",
        "machine path": join(["C:", "\\Users\\", "somebody\\x.txt"]),
        "old path placeholder": "<HO" + "ME>/x",
        "token or key": "gh" + "p_" + "a" * 36,
        "prompt to an assistant": "You are " + "Claude, do the following",
        "manuscript or review": "as the manu" + "script says",
        "private finding identifier": "see E" + "07",
        "private notice": "Do not " + "copy.",
        "human review packet": "an adju" + "dicator",
        "story sentence": "Quillon is the " + "father of nobody",
        "word map": '{"L0' + '1": "father"}',
        "non-Latin script": "\u0633\u0644\u0627\u0645",
        "story row": '[["Quillon", ' + '"father", "Zed"]]',
        "project person": "written by Zor" + "vath",
        "story name": "Quil" + "lon went out",
    }
    with tempfile.TemporaryDirectory() as folder:
        root = Path(folder)
        for i, (rule, text) in enumerate(planted.items()):
            (root / f"p{i:02d}.txt").write_text(text + "\n", encoding="utf-8")
        (root / "PASTE-INTO-X.txt").write_text("x\n", encoding="utf-8")
        (root / "big.json").write_text("0" * (MAX_BYTES + 1), encoding="utf-8")
        (root / "raw.dat").write_bytes(b"\0\1\2")
        (root / "latin1.txt").write_bytes(b"caf\xe9\n")
        (root / "clean.md").write_text("The rule father+sister gave 12 of 14 right answers.\n", encoding="utf-8")
        found = {(rule, rel) for rule, rel, _ in scan(root, pool)}
    wanted = {(rule, f"p{i:02d}.txt") for i, rule in enumerate(planted)}
    wanted |= {("forbidden file", "PASTE-INTO-X.txt"), ("larger than 1 MB", "big.json"),
               ("binary file", "raw.dat"), ("not UTF-8", "latin1.txt")}
    missing = sorted(wanted - found)
    noisy = sorted(rel for _, rel in found if rel == "clean.md")
    known = set(LINE_RULES) | {"story row", "project person", "story name"}
    untested = sorted(known - set(planted))
    print(f"Self-test: {len(wanted) - len(missing)} of {len(wanted)} planted examples found, "
          f"{len(noisy)} false hits on the clean file, {len(untested)} rules without an example.")
    for rule, rel in missing:
        print("  MISSED", rule, rel)
    return not missing and not noisy and not untested


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--root", default=str(HERE))
    parser.add_argument("--self-test", action="store_true")
    parser.add_argument("--names", help="local JSON list of name digests")
    args = parser.parse_args()
    if args.self_test:
        return 0 if self_test() else 1
    hits = list(scan(Path(args.root), names(args.names)))
    found = [hit for hit in hits if hit[:2] not in ALLOWED]
    for rule, rel, number in found:
        print(f"{rule}: {rel}" + (f":{number}" if number else ""))
    count = sum(len(files) for _, _, files in os.walk(args.root))
    print(f"{len(found)} findings in {count} files. {len(hits) - len(found)} reviewed hits are allowed, see ALLOWED. "
          + ("Names were checked against a local list." if args.names else "Names were not checked: no local list was given."))
    return 1 if found else 0


if __name__ == "__main__":
    sys.exit(main())
