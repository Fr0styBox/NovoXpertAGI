R="<WORK>/brain012/"
def edit(p,pairs):
    t=open(p,encoding="utf-8").read()
    for a,b in pairs:
        assert t.count(a)==1,(t.count(a),a[:60]); t=t.replace(a,b)
    open(p,"w",encoding="utf-8",newline="\n").write(t)
edit(R+"run/common12.py",[
 ("self.replies, self.made, self.table = {i: {} for i in self.S}, dict.fromkeys(self.S, 0), {}","self.replies, self.made, self.table = {i: {} for i in self.S}, dict.fromkeys(self.S, 0), {}\n        self.budget = 10 if proposals else 0                  # proposals left in this stratum"),
 ("if self.proposals and out[\"answer\"] is None and self.made[s.id] < 3:\n            taken, best = {frozenset(e[:2]) for e in now}, []","if self.budget and out[\"answer\"] is None and self.made[s.id] < 3:\n            taken, best = {frozenset(e[:2]) for e in now} | {frozenset(s.query)}, []      # never the question itself"),
 ("            key, i = min((o[0][0], i) for i, o in self.table.items() if o)\n            _, group, proposal = self.table[i][0]\n",
  "            view = {i: [x for x in o if self.budget or not x[2]] for i, o in self.table.items()}\n            key, i = min((o[0][0], i) for i, o in view.items() if o)\n            _, group, proposal = view[i][0]\n"),
 ("            self.made[i] += proposal\n","            self.made[i] += proposal\n            self.budget -= proposal\n"),
])
edit(R+"run/score12.py",[
 ("    left = [i for i in base if result[\"P\"","""    # Which tier and which reply stand behind every changed answer against C (all replies that suffice alone).
    report["behind_answers"] = {}
    for arm in ("H", "T", "S", "P"):
        c = Counter()
        for i, r in result[arm, max(QS)].items():
            if r["state"] != C[i]["state"]:
                mine = [x for x in logs[f"{arm}/{base[i].k}"] if x["story"] == i]
                alone = [x for x in mine if look(base[i], truth[i], base[i].apply({frozenset(map(tuple, x["group"])): x["reply"]}))["answer"] == r["answer"]]
                x = alone[0] if alone else None
                tier0 = x and ("proposal" if x["proposal"] else f"tier {frozen['tiers'][i].get(base[i].uid(frozenset(map(tuple, x['group']))))}")
                c[f"{C[i]['state']} to {r['state']}: " + (f"{tier0} {'YES' if x['reply'] else 'NO'}" if x else "several")] += 1
        report["behind_answers"][arm] = dict(c)
    # T is charged for claims that an earlier YES already settled; S and P never meet them.
    entailed = {}
    for k in (4, 8):
        seen, n = {}, 0
        for x in logs[f"T/{k}"]:
            slots = seen.setdefault(x["story"], set())
            mine = {tuple(e[:2]) for e in x["group"]}
            n += mine <= slots
            if x["reply"]:
                slots |= mine
        entailed[k] = n
    report["entailed_charges_T"] = entailed
    # The same replies in the same order give the same walk; labels enter by the replies only.
    again = {}
    for k in (4, 8):
        for arm in ("S", "P"):
            tape = iter(logs[f"{arm}/{k}"])
            log = Walk([s for s in base.values() if s.k == k], arm == "P", frozen["tiers"]).run(max(QS), lambda i, g: next(tape)["reply"])
            again[f"{arm}/{k}"] = log == logs[f"{arm}/{k}"]
    report["walk_repeats_from_its_replies"] = again
    report["exposed"] = dict(S_multi_step=sum(1 for i in base if C[i]["state"] != "correct" and not any(look(base[i], truth[i], base[i].apply({g: g <= truth[i].edges}))["state"] == "correct" for g in base[i].groups.values())),
                             P_absent=sum(1 for i, t in truth.items() if C[i]["state"] != "correct" and {frozenset(e[:2]) for e in t.edges} - {frozenset(e[:2]) for e in base[i].C}))
    left = [i for i in base if result["P\""""),
 ('"left_after_P", "blind_spot",','"left_after_P", "blind_spot", "behind_answers", "entailed_charges_T", "walk_repeats_from_its_replies", "exposed",'),
])
edit(R+"PLAN-12.md",[
 ("At most 3 proposals per story. Rank: after tier 1, before tier 0, smallest distance to emission first.","The pair of the question itself is never proposed, and the checker confirms stated links only, never derived ones. One open proposal per story, at most 3 per story and 10 per stratum. Rank: after tier 1, before tier 0, smallest distance to emission first."),
 ("A claim is never asked twice.","Next question: top of (-current tier, -H alert, margin, tie) over all unasked claims of the stratum. Only the tier is recomputed; alerts, cues and margins stay as in the base read. A claim is never asked twice."),
 ("- Falsifiers. Trace: T does not have more correct answers than H at Q = 50, or loses more than it gains against C. Unresolved if the chosen questions do not differ. S and P fail if they do not beat T, and S, respectively, in correct answers.",
  """- Falsifiers. Trace: T has no more correct answers than H at Q = 50 while at least 6 stories differ, or T loses more answers than it gains against C. Fewer than 6 stories with a different answer state: unresolved. 6 to 0 is the smallest result with p below 0.05.
- Guard: T-H is also counted in wrong pairs. More answers with more wrong pairs reads "answer gain at graph cost, no promotion".
- S and P fail only with at least 5 exposed stories and no net gain over T and S; with fewer they are unresolved. Section 1 suggests about 4 and 3 exposed stories, so unresolved is likely.
- Honest reading of a T win: better order under a scarce budget, not new detection. A tier 1 YES licenses the inverse of a true relation; it does not find an error. Every changed answer is therefore reported by tier and reply."""),
 ("S and P get one reply at a time by design; their selection function receives replies only.","S and P get one reply at a time by design; their selection function receives replies only, and must repeat the same walk from the recorded replies."),
 ("replay with the check withdrawn, which must give back C.","replay of the final graph without that check. No new selection is made in these replays."),
])
t=open(R+"PLAN-12.md",encoding="utf-8").read()
open(R+"PLAN-12.md","w",encoding="utf-8",newline="\n").write(t+"""
## 8. Deviations from the kit, and review
- P uses non-emitted reader scores. The kit limits the matched family to emissions, so P is exploratory and outside it. A to T and S never see these scores.
- S and P are our additions. Their choices depend on earlier replies, so they have no list to freeze.
- A planner agent criticised this plan before the freeze; its points are built in above. T's charges for claims already settled by an earlier YES are counted and reported.
""")
