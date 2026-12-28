import time
from train_branch import HERE, fit, now
def log(s):
    with open(HERE/'progress.log','a') as f: f.write(s+'\n')
for seed in (22301,22302):
    if now()>='15:10:00Z': log(f'{now()} not started D-{seed}'); continue
    fit('D',seed,log,panels=('near','far','decoy'),seen=False)
log(f'{now()} D DONE')
