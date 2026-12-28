"""Arms F and G on their own stories. One warm process, in process only.

  python -B fg.py freeze       hashes of design, code, engine commit and data
  python -B fg.py donors       stage 0: read donors, contrasts, stop rule
  python -B fg.py calibration  stage 1: harm screen
  python -B fg.py scored [N]   stage 2: restartable, outputs only, no labels are opened
  python -B fg.py score        stage 3
"""
import subprocess
from common import *

ENGINE = ROOT / "engine"
CONFIG = load(ROOT / "home/config.json") if (ROOT / "home/config.json").exists() else {}
FILES = ["PLAN-11.md", "NEXT-RULE.md", "ARM-G.md", "run/common.py", "run/fg.py", "run/prepare_fg.py", "run/fg-items.json",
         "sealed/fg-labels.json", "home/config.json", "run/dev-part0.json", "run/dev-part1.json"]
OUT = RUN / "fg"
WORLDS, DIRS, BOUND = (0, 4), ("a2m", "m2a"), 0.20


def engine():
    os.environ["ERGT_HOME"] = CONFIG["ergt_home"]
    sys.path.insert(0, str(ENGINE / "src"))
    import torch
    torch.set_num_threads(2)
    from ergt.nt3 import experience, kinship
    from ergt.nt3.reader import NT3Reader
    return torch, experience, kinship, NT3Reader.from_checkpoint(CONFIG["checkpoints"]["kinship_text"]["path"])


def commit():
    git = lambda *a: subprocess.run(["git", "--no-optional-locks", "-C", str(ENGINE), *a], capture_output=True, text=True).stdout.strip()
    if git("status", "--porcelain") or git("rev-parse", "HEAD") != CONFIG["commit"]:
        raise SystemExit("The engine is not at its clean, configured commit")
    return git("rev-parse", "HEAD")


def check():
    frozen = load(RUN / "F-FROZEN.json")
    changed = [f for f, d in frozen["files"].items() if sha(where(f)) != d]
    if changed or commit() != frozen["engine"]:
        raise SystemExit(f"Changed since the freeze: {changed or 'engine'}")


class Reading:
    """One story, its raw capture, and what an arm makes of it."""
    def __init__(self, item, torch, X, K, reader):
        self.X, self.K, self.reader, self.torch, self.item = X, K, reader, torch, item
        self.cap = X.capture(reader, item["text"], item["genders"], item["question"], item["id"])
        self.names = list(item["genders"])
        self.tokens = self.cap.batch.stories[0].tokens
        self.raw = self.cap.raw_tensor()[0]
        self.replays = 0
        self.base = self.run([])

    def run(self, deltas):
        self.replays += 1
        record, trace = self.X.replay(self.reader, self.cap, {"mode": "F", "deltas": deltas})
        if trace["status"] != "applied":
            raise RuntimeError(trace["reason"])
        return dict(bindings=trace["bindings"], rel={(b["source"], b["relation"], b["target"]) for b in trace["bindings"]},
                    answer=trace["decision"], cells=trace["cells_changed"], shift=trace["max_pointer_shift"])

    def decide(self, rel):
        q = [self.names.index(n) for n in self.item["question"]]
        got = self.K.solve([(a, b, w) for a, w, b in sorted(rel)], *q, self.reader.rules)
        return [got["answer"], got["status"]]

    def z(self, a, m):
        """Log-odds of the four cells between an anchor and a mention, in the order worlds x directions."""
        out = []
        for w in WORLDS:
            for v in (float(self.raw[w, a, m]), float(self.raw[w, m, a])):
                out.append(None if not 0 < v < 1 else __import__("math").log(v / (1 - v)))
        return out

    def cells(self, a, m, delta):
        return [] if a == m else [[w, *((a, m) if d == "a2m" else (m, a)), delta] for w in WORLDS for d in DIRS]   # no edge to itself

    def flags(self, rel):
        T, have = self.K.LEXICON, {(a, b): w for a, w, b in rel}
        return {(a, w, b) for a, w, b in rel if (b, a) not in have or T[have[b, a]][0] != self.K.INVERSE_TYPE[T[w][0]]}


# --- arm F -------------------------------------------------------------------------------------------------------------

def observations(r, edges):
    """[(class, verified, [four log-odds])] of one donor. edges: the stated relations and their inverses, by name."""
    truth = {(r.names.index(a), w, r.names.index(b)) for a, w, b in edges}
    out = []
    for b in r.base["bindings"]:
        s, w, t = b["source"], b["relation"], b["target"]
        cells = []
        if (s, w, t) in truth:
            cells = [(b["source_mention"], True), (b["target_mention"], True)]
        elif not any((s, x, t) in truth for x in r.K.WORDS):
            near = [g for g in truth if g[1] == w and (g[0] == s) != (g[2] == t)]
            if near:
                wrong = {"target" if g[0] == s else "source" for g in near}
                if len(wrong) == 1:
                    cells = [(b[wrong.pop() + "_mention"], False)]
        for m, ok in cells:
            k, z = r.X.site_class(r.tokens, b["anchor"], m), r.z(b["anchor"], m)
            if k is not None and None not in z:
                out.append((k, ok, z))
    return out


def contrasts(donors):
    """donors: {story: observations}. One value per story and class; at least 5 stories on each side."""
    from statistics import mean
    out = {}
    for k in range(16):
        side = {ok: [[mean(z[i] for z in zs) for i in range(4)] for obs in donors.values()
                     if (zs := [z for c, o, z in obs if c == k and o == ok])] for ok in (True, False)}
        n = min(map(len, side.values()))
        if n >= 5:
            v, f = ([mean(x[i] for x in side[ok]) for i in range(4)] for ok in (True, False))
            out[str(k)] = dict(n=[len(side[True]), len(side[False])], zV=v, zF=f, c=[a - b for a, b in zip(v, f)], Q=n / (n + 2))
    return out


def permuted(donors):
    rng, out = random.Random(73210004), {s: [list(o) for o in obs] for s, obs in donors.items()}
    for k in range(16):
        these = [o for obs in out.values() for o in obs if o[0] == k]
        labels = [o[1] for o in these]
        rng.shuffle(labels)
        for o, label in zip(these, labels):
            o[1] = label
    return out


def deltas_f(r, table):
    from math import tanh
    out = []
    for a, m, k in r.X.site_classes(r.tokens, r.cap.batch.stories[0].mention_positions):
        if (t := table.get(str(k))):
            out += [[w, *((a, m) if d == "a2m" else (m, a)), BOUND * t["Q"] * tanh(t["c"][2 * i + j])]
                    for i, w in enumerate(WORLDS) for j, d in enumerate(DIRS)]
    return out


def down_f(r, table):
    keep = set()
    for b in r.base["bindings"]:
        s = 0.0
        for m in (b["source_mention"], b["target_mention"]):
            k = r.X.site_class(r.tokens, b["anchor"], m)
            if k is not None and (t := table.get(str(k))):
                s += sum((1 if c > 0 else -1 if c < 0 else 0) * (z - (v + f) / 2)
                         for z, c, v, f in zip(r.z(b["anchor"], m), t["c"], t["zV"], t["zF"]) if z is not None)
        if s >= 0:
            keep.add((b["source"], b["relation"], b["target"]))
    return keep


# --- arm G -------------------------------------------------------------------------------------------------------------

def reread(r, chosen, rand=False):
    """chosen: relations to re-read. Returns the joint reading and how many re-readings were accepted."""
    base, flags0 = r.base["rel"], r.flags(r.base["rel"])
    rows = sorted((b["anchor"], b["source"], b["target"], n) for n, b in enumerate(r.base["bindings"])
                  if (b["source"], b["relation"], b["target"]) in chosen)[:6]
    used, total, accepted = set(), [], 0
    for *_, n in rows:
        b, options = r.base["bindings"][n], []
        me = (b["source"], b["relation"], b["target"])
        free = {x for x in base if x not in flags0 and x != me and not (x[0] == me[2] and x[2] == me[0])}
        for order, (side, sign) in enumerate((("source", 1), ("source", -1), ("target", 1), ("target", -1))):
            cells = [c for c in r.cells(b["anchor"], b[side + "_mention"], sign * BOUND) if tuple(c[:3]) not in used]
            if not cells:
                continue
            got = r.run(cells)["rel"]
            flags = r.flags(got)
            if flags - flags0 or not free <= got or (got == base if rand else len(flags) >= len(flags0)):
                continue
            options.append((len(flags), len(got ^ base), order, cells))
        if options:
            cells = min(options)[3]
            used |= {tuple(c[:3]) for c in cells}
            total += cells
            accepted += 1
    if not total:
        return r.base, 0
    joint = r.run(total)
    return (r.base, 0) if len(r.flags(joint["rel"])) > len(flags0) else (joint, accepted)


def arms(r, tables):
    out = dict(C=(r.base["rel"], r.base["answer"], 0))
    flags = r.flags(out["C"][0])
    if tables:
        for arm, t in (("F", tables["F"]), ("F-perm", tables["F-perm"])):
            got = r.run(deltas_f(r, t))
            out[arm] = got["rel"], got["answer"], got["cells"]
            if arm == "F":
                shift = got["shift"]
        kept = down_f(r, tables["F"])
        out["F-down"] = kept, r.decide(kept), 0
    joint, accepted = reread(r, flags) if flags else (r.base, 0)
    out["G"] = joint["rel"], joint["answer"], joint["cells"]
    plain = sorted(out["C"][0] - flags)
    pick = random.Random(f"73210005/{r.item['id']}").sample(plain, min(len(flags), len(plain)))
    other, other_n = reread(r, set(pick), rand=True) if pick else (r.base, 0)
    out["G-rand"] = other["rel"], other["answer"], other["cells"]
    kept = out["C"][0] - flags
    out["G-down"] = kept, r.decide(kept), 0
    have, gender = {(a, b) for a, _, b in out["C"][0]}, list(r.item["genders"].values())
    whole = {x for x in out["C"][0] if x not in flags or (x[2], x[0]) not in have}
    whole |= {(b, r.K.inverse_word(w, gender[a]), a) for a, w, b in whole if (b, a) not in have}
    out["G-inv"] = whole, r.decide(whole), 0
    return dict(id=r.item["id"], k=r.item["k"], names=r.names, flags=len(flags), accepted=accepted, rand_accepted=other_n, replays=r.replays,
                shift=shift if tables else None,
                arms={a: dict(rel=sorted(map(list, rel)), answer=ans, cells=c) for a, (rel, ans, c) in out.items()})


# --- stages ------------------------------------------------------------------------------------------------------------

def stage_donors():
    check()
    E, items, labels = engine(), load(RUN / "fg-items.json")["donor"], load(SEALED / "fg-labels-donor.json")
    for row in load(RUN / "dev-part0.json") + load(RUN / "dev-part1.json"):          # amendment 4: the never scored development stories also teach
        items.append(dict(id=row["id"], text=row["text"], genders=row["genders"], question=row["question"], k=4))
        labels[row["id"]] = dict(edges=row["edges"], target=row["target"])
    donors, n = {}, dict(relations=0, false=0, stories=len(items))
    for item in items:
        r = Reading(item, *E)
        donors[item["id"]] = observations(r, labels[item["id"]]["edges"])
        truth = {(a, w, b) for a, w, b in labels[item["id"]]["edges"]}
        n["relations"] += len(r.base["rel"])
        n["false"] += sum((r.names[a], w, r.names[b]) not in truth for a, w, b in r.base["rel"])
    from statistics import median
    tables = {"F": contrasts(donors), "F-perm": contrasts(permuted(donors))}
    size = lambda t: median([abs(c) for x in t.values() for c in x["c"]] or [0])
    entries = 4 * len(tables["F"])
    stop = entries < 4 or size(tables["F"]) < 0.10
    save(OUT / "stage0.json", dict(tables=tables, counts=n, usable_entries=entries, median_abs_c={a: round(size(t), 4) for a, t in tables.items()},
         cells=dict(verified=sum(o[1] for x in donors.values() for o in x), refuted=sum(not o[1] for x in donors.values() for o in x)),
         F_goes_on=not stop, digest=digest(tables)))
    s = load(OUT / "stage0.json")
    print({k: s[k] for k in ("counts", "cells", "usable_entries", "median_abs_c", "F_goes_on", "digest")})
    for k, t in s["tables"]["F"].items():
        print(" class", k, "stories", t["n"], "contrast", [round(c, 2) for c in t["c"]])


def tables():
    s = load(OUT / "stage0.json")
    if digest(s["tables"]) != s["digest"]:
        raise SystemExit("The contrasts changed since stage 0")
    F = s["F_goes_on"] and not (OUT / "stage1.json").exists() or s["F_goes_on"] and load(OUT / "stage1.json")["go"]["F"]
    return s["tables"] if F else None


def stage_read(split, seconds):
    check()
    items, path, began = load(RUN / "fg-items.json")[split], OUT / f"{split}.jsonl", time.time()
    done = {json.loads(l)["id"] for l in path.read_text(encoding="utf-8").splitlines()} if path.exists() else set()
    todo, E, t = [i for i in items if i["id"] not in done], engine(), tables()
    if split == "scored" and not (OUT / "stage1.json").exists():
        raise SystemExit("Stage 1 comes first")
    with open(path, "a", encoding="utf-8") as handle:
        for n, item in enumerate(todo):
            if time.time() - began > seconds:
                break
            handle.write(json.dumps(arms(Reading(item, *E), t)) + "\n")
            handle.flush()
    left = len(items) - len(path.read_text(encoding="utf-8").splitlines())
    print(split, "left", left, "seconds", round(time.time() - began, 1))
    return left


def tallies(split):
    """Per story and arm: right changes, harmful changes, answer before and after. Opens the labels of this split."""
    rows = [json.loads(l) for l in (OUT / f"{split}.jsonl").read_text(encoding="utf-8").splitlines()]
    items, labels = load(RUN / "fg-items.json")[split], load(SEALED / f"fg-labels-{split}.json")
    if [r["id"] for r in rows] != [i["id"] for i in items]:
        raise SystemExit("Incomplete or reordered: " + split)
    out = []
    for r in rows:
        truth, line = {tuple(e) for e in labels[r["id"]]["edges"]}, dict(id=r["id"], k=r["k"], flags=r["flags"], accepted=r["accepted"], arms={})
        name = lambda rel: {(r["names"][a], w, r["names"][b]) for a, w, b in rel}
        state = lambda a: "correct" if a[1] == "answered" and a[0] == labels[r["id"]]["target"] else "wrong" if a[1] == "answered" else "abstained"
        c = name(r["arms"]["C"]["rel"])
        line["errors"] = [len(truth - c), len(c - truth)]
        for a, v in r["arms"].items():
            x = name(v["rel"])
            good = len((x - c) & truth), len((c - x) - truth)
            bad = len((c - x) & truth), len((x - c) - truth)
            line["arms"][a] = dict(good=good, bad=bad, net=sum(good) - sum(bad), state=state(v["answer"]), cells=v["cells"], changed=x != c)
        out.append(line)
    return out


def binomial(g, l):
    from math import comb
    n = g + l
    return 1.0 if not n else min(1.0, 2 * sum(comb(n, i) for i in range(min(g, l) + 1)) / 2 ** n)


def summary(lines, arm):
    v, c = [x["arms"][arm] for x in lines], [x["arms"]["C"]["state"] for x in lines]
    up, down = sum(x["net"] > 0 for x in v), sum(x["net"] < 0 for x in v)
    moves = {}
    for a, x in zip(c, v):
        if a != x["state"]:
            moves[a + " to " + x["state"]] = moves.get(a + " to " + x["state"], 0) + 1
    t = lambda key, i: sum(x[key][i] for x in v)
    R, H = t("good", 0) + t("good", 1), t("bad", 0) + t("bad", 1)
    gained = sum(n for m, n in moves.items() if m.endswith("to correct"))
    lost = sum(n for m, n in moves.items() if m.startswith("correct"))
    return dict(stories_better=up, stories_worse=down, p=round(binomial(up, down), 5), recovered=t("good", 0), false_removed=t("good", 1),
                true_lost=t("bad", 0), false_added=t("bad", 1), answers=moves, answers_gained=gained, answers_lost=lost,
                correct=sum(x["state"] == "correct" for x in v), wrong=sum(x["state"] == "wrong" for x in v),
                stories_with_changed_cells=sum(x["cells"] > 0 for x in v), stories_changed=sum(x["changed"] for x in v),
                harm_ok=3 * H <= R and lost <= 3 and lost <= gained and moves.get("abstained to wrong", 0) <= 2)


def against(lines, a, b):
    up = sum(x["arms"][a]["net"] > x["arms"][b]["net"] for x in lines)
    down = sum(x["arms"][a]["net"] < x["arms"][b]["net"] for x in lines)
    return dict(better=up, worse=down, p=round(binomial(up, down), 5))


def stage_calibration():
    if stage_read("calibration", 100):
        return
    lines, go, out = tallies("calibration"), {}, {}
    for arm in lines[0]["arms"]:
        out[arm] = summary(lines, arm)
    for arm in ("F", "G"):
        s = out.get(arm)
        go[arm] = bool(s) and not (s["answers_lost"] > s["answers_gained"] or s["false_added"] > s["false_removed"])
    save(OUT / "stage1.json", dict(go=go, arms=out))
    print("go", go)
    for arm, s in out.items():
        print(" ", arm, s)


def stage_score():
    check()
    lines, s1 = tallies("scored"), load(OUT / "stage1.json")
    arm = {a: summary(lines, a) for a in lines[0]["arms"]}
    pairs = {f"{a} against {b}": against(lines, a, b) for a, b in (("F", "F-perm"), ("F", "F-down"), ("G", "G-down"), ("G", "G-inv"), ("G", "G-rand"),
             ("G-inv", "G-down"), ("F", "G")) if a in arm and b in arm}
    ALPHA, verdict = 0.025, {}
    wins = lambda a: arm[a]["p"] < ALPHA and arm[a]["stories_better"] > arm[a]["stories_worse"]
    beats = lambda a, b: (x := pairs[f"{a} against {b}"])["p"] < 0.05 and x["better"] > x["worse"]
    if "F" in arm:
        verdict["F"] = ("supported-on-this-panel" if wins("F") and beats("F", "F-perm") and beats("F", "F-down") and arm["F"]["harm_ok"] else
                        "nonspecific" if wins("F") and not beats("F", "F-perm") else
                        "downstream-suffices" if wins("F") or wins("F-down") else
                        "contradicted" if arm["F"]["stories_with_changed_cells"] >= 300 else "inconclusive")
    else:
        verdict["F"] = "harmful" if load(OUT / "stage0.json")["F_goes_on"] else "refuted at stage 0"
    flagged = sum(x["flags"] > 0 for x in lines)
    G = ("inconclusive" if flagged < 40 else "supported-on-this-panel" if wins("G") and beats("G", "G-down") and beats("G", "G-inv") and arm["G"]["harm_ok"]
         else "graph-suffices" if wins("G") or wins("G-down") or wins("G-inv") else "contradicted")
    verdict["G"] = G if s1["go"]["G"] else "harmful at calibration"
    errors = [sum(x["errors"][i] for x in lines) for i in (0, 1)]
    save(OUT / "scores.json", dict(verdicts=verdict, arms=arm, pairs=pairs, stories=len(lines), flagged_stories=flagged, raw_missing=errors[0], raw_false=errors[1],
         by_length={k: {a: summary([x for x in lines if x["k"] == k], a) for a in arm} for k in (4, 8)}))
    print("verdicts", verdict, "stories", len(lines), "flagged", flagged, "missing", errors[0], "false", errors[1])
    for a, s in arm.items():
        print(" ", a, s)
    for a, s in pairs.items():
        print(" ", a, s)


if __name__ == "__main__":
    what = sys.argv[1]
    if what == "freeze":
        if (RUN / "F-FROZEN.json").exists():
            raise SystemExit("Already frozen")
        every, items = load(SEALED / "fg-labels.json"), load(RUN / "fg-items.json")
        for split, rows in items.items():
            save(SEALED / f"fg-labels-{split}.json", {i["id"]: every[i["id"]] for i in rows})
        FILES += [f"sealed/fg-labels-{s}.json" for s in items]
        save(RUN / "F-FROZEN.json", dict(files={f: sha(where(f)) for f in FILES}, engine=commit()))
        print("frozen", sha(RUN / "F-FROZEN.json"))
    else:
        with ledger("fg " + what, "F"):
            {"donors": stage_donors, "calibration": stage_calibration, "scored": lambda: stage_read("scored", int(sys.argv[2]) if len(sys.argv) > 2 else 100),
             "score": stage_score}[what]()
