import io, contextlib
with contextlib.redirect_stdout(io.StringIO()): exec(open("part3.py", encoding="utf-8").read())
cs, O = RES["natural"]; tab = Counter(); alt = defaultdict(float); nodec = defaultdict(float)
for k, c in cs.items():
    E, q, sex, facts, g = INFO[k[0]]; f2 = set(facts)
    for z in c["no"]:
        if z in facts or inv(z, sex) in facts: continue
        a, st, _ = ans(facts, z[:2], RULES); m = z in c["menu"]["alert_first"]
        lab = "implied" if a == z[2] else "contradicted by the true links" if a else "undecided from the true links"
        tab[lab, "alert_first menu" if m else "other"] += 1
        if lab == "implied": f2 |= {z}; print("implied case", k[0][:6], k[1], "after NO", "right" if c["no"][z] == g else "wrong" if c["no"][z] else "none")
        if lab.startswith("undecided") and m: nodec[k] += 1
    old = INFO[k[0]]; INFO[k[0]] = E, q, sex, f2, g; o = outcomes(k, c); INFO[k[0]] = old
    for r in ("right","five"): alt[r] += net(o, "alert_first", r)-net(o, "keep", r)
print(dict(tab)); print("difference if implied claims count as true", dict(alt), "clashes with an undecided claim in the menu", len(nodec))
for r in ("right","five"):
    by = defaultdict(float)
    for k in cs: by[k[0]] += net(O[k], "alert_first", r)-net(O[k], "keep", r)
    v = [x for x in by.values() if abs(x) > 1e-9]; t = sum(v); hit = sum(abs(sum(x*s for x, s in zip(v, sg))) >= t-1e-9 for sg in product((1,-1), repeat=len(v)))
    print("sign flip", r, sorted(round(x, 2) for x in v), "two-sided p", hit/2**len(v))
c2 = Counter((dg([sorted(map(list, INFO[k[0]][3])), INFO[k[0]][2]]), hd["cases"][k[0]]["fault"]) for k in rows["challenge"]); print("max cases per true graph and fault", max(c2.values()))
