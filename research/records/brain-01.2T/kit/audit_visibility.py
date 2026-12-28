"""Descriptive audit of existing NT3 archived readings. Stdlib, no model execution.

Usage: python -B audit_visibility.py PATH_TO_STUDY
An inverse-consistent claim is one whose opposite has the inverse abstract
type. This matches an earlier descriptive audit. The private G code may
use a stricter rule. Keep its original rule in the prospective comparison.
"""
from collections import Counter, defaultdict
from pathlib import Path
import ast
import csv
import json
import re
import sys

def rows(path):
    with path.open(encoding='utf-8-sig', newline='') as f:
        yield from csv.DictReader(f)

def lexicon(path):
    wanted = {}
    for stmt in ast.parse(path.read_text(encoding="utf-8")).body:
        if isinstance(stmt, ast.Assign) and len(stmt.targets)==1 and getattr(stmt.targets[0], 'id', None)=='INVERSE_TYPE':
            wanted['INVERSE_TYPE'] = ast.literal_eval(stmt.value)
        if isinstance(stmt, ast.AnnAssign):
            name = getattr(stmt.target, 'id', None)
            if name in ('LEXICON','INVERSE_TYPE'):
                wanted[name] = ast.literal_eval(stmt.value)
    return wanted["LEXICON"], wanted["INVERSE_TYPE"]

def text_index(text, names, lex):
    """Visible words, punctuation and tagged mentions only. No generator fields."""
    index = {name:i for i,name in enumerate(names)}
    lookup = defaultdict(list)
    for span in re.split(r'(?<=[.!?])\s+',text):
        people = {index[w] for w in re.findall(r'\[([^\]]+)\]',span) if w in index}
        other_words = re.sub(r'\[[^\]]+\]', ' ', span).lower()
        tokens = set(re.findall(r"[a-z]+(?:-[a-z]+)*",other_words))
        types = {t for w,(t,_) in lex.items() if w in tokens or w+'s' in tokens}
        for a in people:
            for b in people:
                if a != b:
                    lookup[a,b].append(types)
    return lookup

def lacks_cue(index, pair, word, lex, inv):
    t = lex[word][0]
    return not any(t in kinds or inv[t] in kinds for kinds in index.get(pair, ()))

def flags(index, emitted, lex, inv):
    """Isolate the risk policy. Its inputs contain no reference fields."""
    flags = {}
    for (a,b),word in emitted.items():
        t = lex[word][0]
        reverse = emitted.get((b,a))
        if not reverse or lex[reverse][0]!=inv[t]:
            flags[a,b] = "inverse_alert"
        else:
            both = index.get((a,b), ())
            if not both:
                flags[a,b] = "no_shared_sentence"
            elif lacks_cue(index, (a,b), word, lex, inv):
                flags[a,b] = "shared_no_matching_type"
            else:
                flags[a,b] = "shared_matching_type"
    return flags

def load_panel(base, split, lex):
    path = base/"data"/"nt3"
    if split != "validation":
        path /= "panels"
    visible = {}
    for row in rows(path/(split+'.csv')):
        names = [v.rsplit(':',1)[0] for v in row["genders"].split(",")]
        if len(set(names))!=len(names) or row["id"] in visible:
            raise ValueError("ambiguous story")
        # Store explicit entity metadata only for a separate optional diagnostic.
        genders = [v.rsplit(':',1)[1] for v in row["genders"].split(",")]
        visible[row["id"]] = (text_index(row["story"],names,lex), genders)
    return visible

def read_anchors(p):
    pred = defaultdict(dict)
    for row in rows(p):
        k = (int(row["source"]),int(row["target"]))
        if k in pred[row['id']]:
            raise ValueError('duplicate reading')
        pred[row["id"]][k] = row['read']
    return pred

def audit(folder, text, lex, inv):
    # All predictions and flags are fixed before opening the scoring fields.
    p = folder/"anchors.csv"
    pred = read_anchors(p)
    marked = {i:flags(text[i][0],a,lex,inv) for i,a in pred.items()}
    universe = {row["id"] for row in rows(folder/"rows.csv")}
    if universe != set(text) or not set(pred) <= universe:
        raise ValueError("story universe mismatch")
    counts = Counter()
    pair_keys = defaultdict(set)
    for row in rows(p):
        i = row['id']
        a,b = int(row['source']),int(row['target'])
        bad = row['read']!=row['gold']
        if int(row['read_correct']) != int(not bad):
            raise ValueError("bad scoring entry")
        f = marked[i][a,b]
        cats = ['all',f]
        if f != 'inverse_alert':
            cats.append('consistent')
            if f != 'shared_matching_type':
                cats.append('text_alert_given_consistent')
            # Independent schema check. Never use on real people or infer from names.
            mismatch = lex[pred[i][a,b]][1] != text[i][1][b]
            if mismatch:
                cats.append('schema_conflict_given_consistent')
            if f != 'shared_matching_type' or mismatch:
                cats.append('text_or_schema_alert_given_consistent')
        for cat in cats:
            counts[cat]+=1
            counts[cat+'_wrong']+=int(bad)
            pair_keys[cat].add((i,min(a,b),max(a,b)))
            if bad:
                pair_keys[cat+'_wrong'].add((i,min(a,b),max(a,b)))
    counts["stories"]=len(universe)
    for name,keys in pair_keys.items():
        counts[name+'_pairs']=len(keys)
    return counts

def main(root):
    base=root/"natural_text_nt3"
    lex, inv = lexicon(base/"ergt_text"/"kinship.py")
    result = {}
    for split in ('dev_t1','dev_t4','validation','t1'):
        text = load_panel(base,split,lex)
        seeds = {}
        total=Counter()
        for seed in (21101,22307,23509,24733):
            folder=base/"results"/"final"/"ergt_identity"/("seed_"+str(seed))/"eval"/split
            seed_result=audit(folder,text,lex,inv)
            seeds[str(seed)] = seed_result
            total.update(seed_result)
        result[split]=dict(unique_stories=len(text),sum_over_readings=total,by_seed=seeds)
    return result

if __name__=='__main__':
    print(json.dumps(main(Path(sys.argv[1])),sort_keys=True,indent=2))
