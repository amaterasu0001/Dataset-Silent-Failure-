import json, glob, os
tot = [0, 0, 0, 0]
for f in sorted(glob.glob('results/agents/*.jsonl')):
    c = [json.loads(l)['candidates'][0] for l in open(f, encoding='utf-8')]
    op = sum(not x['labels']['orig'] for x in c)
    ap = sum(x['labels']['abs'] is False for x in c)
    sf = sum((not x['labels']['orig']) and x['labels']['abs'] is True for x in c)
    na = sum(x['labels']['abs'] is None for x in c)
    tr = sum(x['features'].get('has_traj', 0) > 0 for x in c)
    print(f"{os.path.basename(f)[:-6]:48s} records={len(c)} orig_pass={op} abs_pass={ap} silent={sf} abs_missing={na} has_traj={tr}")
    tot = [tot[0]+op, tot[1]+ap, tot[2]+sf, tot[3]+len(c)]
print('total records', tot[3], 'orig_pass', tot[0], 'abs_pass', tot[1], 'potential silent failures', tot[2])
