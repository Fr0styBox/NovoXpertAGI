"""Development stories used only to choose the one signature of the C/D/E test. Never scored. python -B prepare_dev.py N of 2 parts, then select_key.py."""
from common import *
if __name__ == "__main__":
    n = int(sys.argv[1])
    K, G, rules, pool, names = resources()
    g, rows = direct_generator(G, K)(pool, names, rules, random.Random(f"73120001/{n}")), []
    while len(rows) < 250:
        if row := g.story(4, "x", 0, "distractors"):
            genders, edges, ask = gold(row, K)
            rows.append(dict(id=f"dev{n}-{len(rows):03d}", text=row["story"], genders=genders, question=ask, edges=edges, target=row["target_text"]))
    save(RUN / f"dev-part{n}.json", rows)
    print(n, len(rows))
