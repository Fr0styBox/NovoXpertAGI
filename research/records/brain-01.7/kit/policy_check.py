"""Offline Brain 01.6 rule-probe audit. Usage: python policy_check.py RETURN.zip

Reads only data members, never extracts or executes any archive contents.
Checks forecast-to-choice consistency and replays one-query policies on frozen
sibling predictions. Results are descriptive, with no new reader evaluation.
"""
import collections
import gzip
import hashlib
import itertools
import json
import statistics
import sys
import zipfile

if not __debug__:
    raise SystemExit("Run without -O so assertions are enabled")
if len(sys.argv) != 2:
    raise SystemExit("Usage: python policy_check.py RETURN.zip")
z = zipfile.ZipFile(sys.argv[1])


def data(k):
    member, = (n for n in z.namelist() if '/'+k+'.' in n)
    a = z.read(member)
    if member.endswith('.gz'):
        a = gzip.decompress(a)
    return [json.loads(l) for l in a.splitlines()] if '.jsonl' in member else json.loads(a)


plans = {p['episode']: p for p in data('plan')['episodes']}
read = {r['case']: r for r in data('readings')}
fc = collections.defaultdict(dict)
alert = {}
for row in data('forecasts'):
    u, i = row['donor'], row['completion']
    assert i not in fc[u]
    fc[u][i] = row['answer']
    assert alert.setdefault(u, row['inconsistent_reading']) == row['inconsistent_reading']
admitted, kinds = {}, collections.defaultdict(set)
for x in data('snapshots'):
    if x.get('rules'):
        s = x['id']
        first = admitted.setdefault(s, x)
        for field in ('episode', 'grade', 'rules', 'receipts', 'canonical_roots', 'support'):
            assert first[field] == x[field]
        kinds[s].add(x['kind'])
stress = [s for s, x in admitted.items() if x['grade'] in ('wrong', 'mixed') and 'both, adaptive' in kinds[s]]
clean = [s for s in admitted if 'clean' in kinds[s]]
assert (len(stress), len(clean)) == (14, 8)
for s, x in admitted.items():
    assert set(x['canonical_roots']) == {read[u]['canonical_root'] for u, _ in x['receipts']}
    aliases = {'family-'+u for u, _ in x['receipts']}
    assert all(set(support) <= aliases for support in x['support'].values())
    p = plans[x['episode']]
    assert p['completions'] == [list(w) for w in itertools.product(*p['domains'])]
    assert len(set(p['peer_bank'])) == 3
    assert all(plans[read[u]['episode']]['completions'] == p['completions'] for u in p['peer_bank'])
stores = data('support')
for store in stores:
    for receipt in store['receipts']:
        assert receipt['canonical_root'] == read[receipt['record_alias']]['canonical_root']


def candidate(s, u):
    """Determine probe eligibility from learned values and forecasts only."""
    snapshot = admitted[s]
    worlds = plans[snapshot['episode']]['completions']
    rules = {int(j): v for j, v in snapshot['rules'].items()}
    assert set(fc[u]) == set(range(len(worlds)))
    inside = {i for i, w in enumerate(worlds) if all(w[j] == v for j, v in rules.items())}
    outside = set(range(len(worlds))) - inside
    answers = {fc[u][i] for i in inside}
    if len(answers) != 1 or None in answers:
        return None
    y, = answers
    diff = {i for i in outside if fc[u][i] not in (None, y)}
    if not diff:
        return None
    # A local contrast changes one learned slot while keeping others fixed.
    # A forced slot must agree in every surviving completion after a YES.
    touched, forced = set(), set()
    for j in rules:
        rivals = {i for i in outside if worlds[i][j] != rules[j]}
        local = {i for i in rivals if all(worlds[i][k] == rules[k] for k in rules if k != j)}
        if local & diff:
            touched.add(str(j))
        if rivals and rivals <= diff:
            forced.add(str(j))
    return {'expected': y, 'separates': len(diff), 'rivals': len(outside),
            'alert': alert[u], 'touched': touched, 'forced': forced}


def tie(u):
    return hashlib.sha256(('B016-v1|' + u).encode()).digest()


probes, candidates = {}, {}
for probe in data('probes'):
    s, bank = probe['snapshot'], probe['bank']
    assert (s, bank) not in probes
    probes[s, bank] = probe
    a = admitted[s]
    p = plans[a['episode']]
    assert probe['episode'] == a['episode']
    unused = set(p['menu']) - {d for d, _ in a['receipts']}
    banks = {'leftover': unused, 'fresh': set(p['fresh_bank']), 'peer': set(p['peer_bank'])}
    joint = unused | banks['peer']
    donors = set(probe['donors_read'])
    assert len(donors) == len(probe['donors_read']) == probe['size']
    if bank == 'joint3':
        assert donors <= joint and len(donors) == 3
    else:
        assert donors == banks.get(bank, joint)
    assert not {read[u]['canonical_root'] for u in donors}.intersection(a['canonical_roots'])
    options = {u: c for u in donors if (c := candidate(s, u))}
    candidates[s, bank] = options
    assert set(options) == {opt['uid'] for opt in probe['options']}
    assert len(options) == probe['eligible'] == len(probe['options'])
    for opt in probe['options']:
        for field in ('expected', 'rivals', 'separates', 'alert'):
            assert opt[field] == options[opt['uid']][field]
    pick = probe['pick']
    assert donors - set(options) == set(probe['without_a_probe'])
    assert set(options) - {pick} == set(probe['skipped'])
    assert probe['label_cost'] == int(bool(options))
    if not options:
        assert pick is None and probe['reply'] is None and probe['outcome'] == 'stop'
        continue
    assert pick in options
    if bank != 'joint, hash order':
        chosen = min(options, key=lambda u: (alert[u] if bank == 'joint, clean reading first' else False,
                                             -options[u]['separates'], tie(u)))
        assert chosen == pick
    for field in ('expected', 'separates', 'alert'):
        assert options[pick][field] == probe[field]
    assert probe['answer'] == read[pick]['reference']
    yes = probe['expected'] == probe['answer']
    assert probe['reply'] == ('YES' if yes else 'NO')
    assert probe['outcome'] == ('match' if yes else 'dispute')

assert len(probes) == len(admitted)*7
matches = []
for (s, bank), x in probes.items():
    if s in stress and x['reply'] == 'YES' and bank in ('leftover', 'peer', 'fresh', 'joint', 'joint3'):
        opt = candidates[s, bank][x['pick']]
        wrong = {j for j, v in admitted[s]['rules'].items() if v != plans[x['episode']]['true_values'][int(j)]}
        matches.append((s, x['pick'], len(wrong & opt['touched'])))

scores = collections.defaultdict(dict)
for x in data('scores'):
    if x['arm'] == 'accept':
        s, u = x['condition'], x['case']
        assert x['target_teacher_attempts'] == 0 and u not in scores[s]
        assert x['reference'] == read[u]['reference'] and x['role'] == read[u]['role']
        assert x['episode'] == read[u]['episode'] == admitted[s]['episode']
        scores[s][u] = x
assert all(len(scores[s]) == 12 for s in admitted)


def net(s, field, role=None):
    return sum(0 if x[field] is None else 1 if x[field] == x['reference'] else -1
               for x in scores[s].values() if role is None or role == x['role'])


def subset(s, slots):
    """Only use a recorded outcome for the exact same episode, cases and rules."""
    x = admitted[s]
    rules = {k: v for k, v in x['rules'].items() if k in slots}
    if not rules:
        return net(s, 'before')
    values = set()
    for t, y in admitted.items():
        if x['episode'] == y['episode'] and rules == y['rules']:
            assert set(scores[t]) == set(scores[s])
            values.add(tuple(scores[t][u]['after'] for u in sorted(scores[t])))
            value = net(t, 'after')
    if len(values) != 1:
        return None
    return value


def policy(s, mode='logged', bank='joint', noise=0.0, hold=None, role=None):
    """Pre-label selection controls. Alternative picks are retrospective."""
    q, opts = probes[s, bank], candidates[s, bank]
    before, after = net(s, 'before', role), net(s, 'after', role)
    if not opts:
        return after
    if mode == 'logged':
        picks = [q['pick']]
    elif mode == 'touch_first':
        picks = [min(opts, key=lambda u: (-len(opts[u]['touched']), -opts[u]['separates'], tie(u)))]
    elif mode == 'max_ties':
        picks = [u for u in opts if opts[u]['separates'] == max(c['separates'] for c in opts.values())]
    elif mode == 'uniform':
        picks = sorted(opts)
    else:
        raise ValueError(mode)
    values = []
    for u in picks:
        truthful_yes = read[u]['reference'] == opts[u]['expected']
        probability = (1-noise) if truthful_yes else noise
        if hold and probability:
            assert role is None
            yes_value = subset(s, opts[u][hold])
            if yes_value is None:
                return None
        else:
            yes_value = after
        values.append(probability * yes_value + (1-probability) * before)
    return statistics.mean(values)


def total(cohort, **kw):
    values = [policy(s, **kw) for s in cohort]
    return None if None in values else round(sum(values), 6)


def weighted(cohort, field=None, **kw):
    return statistics.mean(statistics.mean(net(s, field) if field else policy(s, **kw)
                                           for s in cohort if admitted[s]['episode'] == e) for e in plans)


results = data('metrics')['results']
summary = {}
effects = []
for label, cohort in (('stress', stress), ('clean', clean)):
    official = results['arms_'+label]
    for bank in {b for _, b in probes}:
        for noise, name in ((0, 'right'), (0.05, 'five'), (1, 'flipped')):
            observed = total(cohort, bank=bank, noise=noise)
            assert abs(observed - official['rule: '+bank+', '+name]['net']) < 1e-6
    effect = weighted(cohort, noise=.05) - weighted(cohort, 'after')
    effects.append(effect)
    summary[label] = {
        'snapshots': len(cohort),
        'distinct_sibling_cases': len({u for s in cohort for u in scores[s]}),
        'joint_reply_counts': dict(collections.Counter(probes[s, 'joint']['reply'] or 'STOP' for s in cohort)),
        'no_lesson': sum(net(s, 'before') for s in cohort),
        'accept': sum(net(s, 'after') for s in cohort),
        'joint': total(cohort), 'joint_5pct': total(cohort, noise=.05),
        'equal_episode_delta_5pct': round(effect, 6),
        'role_no_lesson_accept_joint': {role: [sum(net(s, 'before', role) for s in cohort),
                                               sum(net(s, 'after', role) for s in cohort),
                                               total(cohort, role=role)]
                                        for role in ('exposed', 'open', 'unsupported', 'unaffected')},
        'retrospective_logged_joint_hold_untested_after_yes': total(cohort, hold='touched'),
        'retrospective_logged_joint_keep_only_forced_after_yes': total(cohort, hold='forced'),
        'retrospective_more_slots_first': total(cohort, mode='touch_first'),
        'retrospective_more_slots_and_hold_untested': total(cohort, mode='touch_first', hold='touched'),
        'retrospective_max_separation_uniform_ties': total(cohort, mode='max_ties'),
        'retrospective_uniform_over_all_eligible': total(cohort, mode='uniform'),
        'recorded_hash_order': total(cohort, bank='joint, hash order'),
    }

residuals = {}
for reply in ('NO', 'YES', 'STOP'):
    differences = [net(s, 'before') - net(s, 'after') for s in stress
                   if (probes[s, 'joint']['reply'] or 'STOP') == reply]
    residuals[reply] = {'count': len(differences), 'no_lesson_minus_accepted': sum(differences),
                        'positive_differences': sum(d for d in differences if d > 0),
                        'negative_differences': sum(d for d in differences if d < 0)}
assert {u for s in stress for u in scores[s]} == {u for s in clean for u in scores[s]}
print(json.dumps({
    'audit': {
        'stress_joint_sibling_differences_by_reply': residuals,
        'identical_sibling_ID_sets_between_cohorts': True,
        'unique_admissions': len(admitted), 'probes': len(probes),
        'eligible_option_records': sum(map(len, candidates.values())),
        'reported_bank_noise_totals_reproduced': 42,
        'five_bank_wrong_bundle_yes_events': len(matches),
        'distinct_affected_admissions': len({s for s, _, _ in matches}),
        'distinct_chosen_donors_for_wrong_yes': len({u for _, u, _ in matches}),
        'events_touching_wrong_slot': sum(c for _, _, c in matches),
        'support_lists_using_alias_space': sum(len(x['support']) for x in admitted.values()),
        'store_receipts_confirmed_canonical': sum(len(x['receipts']) for x in stores),
        'wrong_yes_with_equally_ranked_contradiction': sum(
            q['reply'] == 'YES' and any(c['separates'] == q['separates'] and
                                       c['expected'] != read[u]['reference']
                                       for u, c in candidates[s, b].items())
            for (s, b), q in probes.items() if s in stress and b == 'joint'),
        'clean_joint_yes_with_some_learned_slots_not_forced': sum(
            q['reply'] == 'YES' and len(candidates[s, b][q['pick']]['forced']) < len(admitted[s]['rules'])
            for (s, b), q in probes.items() if s in clean and b == 'joint'),
        'illustrative_break_even_bad_lesson_fraction_at_5pct': round(-effects[1]/(effects[0]-effects[1]), 6),
    },
    'net_scores': summary,
    'scope': [
        'Fresh siblings only. No model execution, historical index audit or data generation.',
        'All bank memberships checked except the joint3 subsampling order. It is checked as a subset.',
        'The hash-control picks were checked for eligibility and scored as recorded. Its tie seed was not inferred.',
        'Alternative policies reuse existing predictions and the known answer for the selected donor only.',
        'Holding after YES substitutes recorded identical rule subsets. STOP retains the original lesson.',
        'A touched slot has a local contrast. A forced slot agrees in all completions left by a truthful YES when unknowns survive.',
        'Reweighted scores are descriptive. Costs are zero in the illustrative break-even calculation.'
    ]}, indent=2))
