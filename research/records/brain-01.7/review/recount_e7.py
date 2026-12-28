import io, contextlib
with contextlib.redirect_stdout(io.StringIO()): exec(open("<WORK>/brain017/review/recount_more.py").read())
g = clean["e7"]; u, y, z = g["o"]["Casked"]; d, a, b = EP["e7"].where[u]; tr = [tuple(e) for e in gold["stories"][d]["edges"]]
r = K.solve(sorted(tr), a, b, RULES)["answer"]
print("read right", set(tr) == set(panel[d]), "table==forecast", r == y, "table==reply", r == z)
Q = Counter()
for g in LES:
    o = g["o"]; qs = [q[0] for q in o["asked"]] + ([o["Casked"][0]] if "Casked" in o else [])
    for u in qs:
        d, a, b = EP[g["ep"]].where[u] if u in EP[g["ep"]].where else (u, *q_of(u)); s = K.solve(sorted(tuple(e) for e in gold["stories"][d]["edges"]), a, b, RULES)["answer"]; t = reply(g["ep"], u)
        Q["asked, table and sealed reply " + ("equal" if s == t else "differ")] += 1
print(Q)
