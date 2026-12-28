import json, time
from train_branch import *
m = build('E', 22301)
rows, fr = train_stream(40 * BATCH), load_inputs('far')
t = time.monotonic(); train(m, 22301, 40, rows); a = (time.monotonic() - t) / 40
t = time.monotonic(); predict(m, fr[:96]); b = (time.monotonic() - t) / 96
p = lambda fits, steps, ev: fits * (steps * a + ev * b) / 60
r = dict(s_per_step=a, s_per_row_far=b, time=now(), projection_minutes=dict(full=p(6, 400, 1104), drop1=p(6, 400, 840),
    drop2=p(5, 400, 840), drop3=p(5, 300, 840), drop4=p(5, 300, 680), drop5=p(4, 300, 680)))
G = json.load(open(HERE / 'gates.json')); assert 'gate4_retime' not in G
G['gate4_retime'] = r; json.dump(G, open(HERE / 'gates.json', 'w'), indent=1); print(r)
