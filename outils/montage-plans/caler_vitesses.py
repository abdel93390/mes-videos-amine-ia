#!/usr/bin/env python3
"""Cale chaque plan sur sa voix SANS déborder sur le plan suivant : si la voix (plus 0,45 s) dure plus que ses images,
TOUT le groupe de plans de la phrase (voix_plans) est ralenti (0,6 au plus lent), au lieu de repousser la fin du
dernier plan dans la source (ce que fait monter.py, et qui peut passer la coupure et montrer le plan d'après).
Les fenêtres between(t,a,b) des filtres (delogo d'un émoji qui n'est là qu'un moment) sont recalées sur la nouvelle
vitesse. Relancer le script ne les décale pas une 2e fois (fenêtre d'origine gardée dans "filtre0").
Les voix doivent être en cache : rien n'est payé (CACHE_SEUL=1).

usage : python3 caler_vitesses.py travail/<REF>/plans/<nom>.json   (réécrit le fichier ; kit/monter.py à côté de plans/)
        KIT=<chemin de monter.py> pour un autre emplacement."""
import json, os, re, subprocess, sys

f = sys.argv[1]
K = os.environ.get('KIT') or os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(f))), 'kit', 'monter.py')
plan = json.load(open(f))
for e in plan['plans'] + [plan['fin']]:
    e.pop('vitesse', None)
    if e.get('filtre'):
        e['filtre'] = e.setdefault('filtre0', e['filtre'])
json.dump(plan, open(f, 'w'), ensure_ascii=False, indent=1)
out = subprocess.run([sys.executable, K, f, '--voix'], capture_output=True, text=True, env=dict(os.environ, CACHE_SEUL='1'))
if out.returncode:
    sys.exit(out.stdout + out.stderr)
elems = plan['plans'] + [plan['fin']]
for l in out.stdout.splitlines():
    m = re.match(r'\s*voix (\d+) \((\d+) plans?\) : ([0-9.]+) s pour ([0-9.]+) s', l)
    if not m:
        continue
    i, n, d, dg = int(m.group(1)), int(m.group(2)), float(m.group(3)), float(m.group(4))
    besoin = d + 0.45
    if besoin > dg:
        v = round(max(dg / besoin, 0.6), 3)
        if v < 0.7:
            print('  ATTENTION plan %d : ralenti %.2f' % (i, v))
        for e in elems[i:i + n]:
            e['vitesse'] = v
            if e.get('filtre0'):
                e['filtre'] = re.sub(r"between\(t,([0-9.\-]+),([0-9.]+)\)",
                                     lambda mm: 'between(t,%.3f,%.3f)' % (float(mm.group(1)) / v, float(mm.group(2)) / v), e['filtre0'])
        print('  voix %d : %.2f s pour %.2f s -> vitesse %.3f' % (i, d, dg, v))
tot = sum((float(e['fin']) - float(e['debut'])) / float(e.get('vitesse', 1)) for e in elems)
print('%s : durée prévue %.1f s' % (plan['nom'], tot))
json.dump(plan, open(f, 'w'), ensure_ascii=False, indent=1)
