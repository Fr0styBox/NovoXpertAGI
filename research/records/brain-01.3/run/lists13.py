"""Planner: tiers, proof sets and the fixed orders. Opens items.json and panel.jsonl only. python -B lists13.py"""
from common13 import *
from collections import Counter


def panel(folder=HERE):
    rows = {(r := json.loads(l))["id"]: r for l in (folder / "panel.jsonl").read_text().splitlines()}
    items = load(folder / "items.json")
    if set(rows) != {i["id"] for i in items}:
        raise SystemExit("The reading is incomplete")
    return {i["id"]: Story(i, rows[i["id"]]["edges"], rows[i["id"]]["margins"], rows[i["id"]]["logits"]) for i in items}


def main(S):
    out = dict(orders={}, tiers={}, proof={}, moved_by_fill={}, seconds={}, pool={})
    for k in (4, 8):
        here, t0, moved, count = [s for s in S.values() if s.k == k], time.time(), Counter(), Counter()
        claims, tiers, proof = {}, {}, {}
        for s in here:
            r, notes = s.ranks({})
            before = s.tiers(s.C)[1]                                   # the 01.2T tiers, without the answering view
            claims |= s.claims
            for u, (t, p) in r.items():
                tiers[u], proof[u] = t, p
                moved[f"{before[u]} to {t}"] += 1
            count["claims"] += len(r)
            count["alerted"] += sum(c.inverse_alert or c.no_text_support for c in s.claims.values())
            count["priority"] += sum(t > 0 for t, _ in r.values())
            count["in proof"] += sum(p for _, p in r.values())
            count["in proof and alerted"] += sum(p and (s.claims[u].inverse_alert or s.claims[u].no_text_support) for u, (_, p) in r.items())
            count["priority and alerted"] += sum(t > 0 and (s.claims[u].inverse_alert or s.claims[u].no_text_support) for u, (t, _) in r.items())
            count["answer switch outside the proof"] += notes["outside"]
            count["priority with a filled hypothetical branch"] += notes["filled"]
            count["stories without a trace"] += s.untraced
            count["no answer, plain"] += s.ask(s.C, fill=False)[0] is None
            count["no answer, view"] += s.ask(s.C)[0] is None
        h = sorted(claims, key=lambda u: h_key(claims[u]))
        if h != list(plan(claims.values(), "H", len(claims))):
            raise SystemExit("H differs from 01.2T")
        out["orders"][f"H/{k}"], out["orders"][f"T/{k}"] = h, sorted(h, key=lambda u: -tiers[u])
        out["orders"][f"W/{k}"] = list(proof_control(h, proof))
        out["tiers"] |= tiers
        out["proof"] |= proof
        out["pool"][k], out["moved_by_fill"][k], out["seconds"][k] = dict(count), dict(moved), round(time.time() - t0, 1)
    out["digest"] = digest([out["orders"], out["tiers"]])
    return out


if __name__ == "__main__":
    with ledger("trace and fixed orders"):
        out = main(panel())
        if (HERE / "lists.json").exists():
            print("again, same digest:", load(HERE / "lists.json")["digest"] == out["digest"])
        else:
            save(HERE / "lists.json", out)
        print({k: out[k] for k in ("pool", "moved_by_fill", "seconds", "digest")})
