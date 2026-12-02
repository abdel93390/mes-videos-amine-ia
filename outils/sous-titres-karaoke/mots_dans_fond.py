"""Karaoké sur une vidéo à fond sombre : refait les boîtes des mots d'un plan.json (karaoke_fini.py) en ne regardant QUE
les lettres posées dans le fond sombre (comparaison avec la même vidéo sans fond), pour que la craie, la main ou le
flacon ne soient plus pris pour des mots, et que deux lignes serrées ne soient plus collées (FB1464, 02/12/2026).
Usage : python3 mots_dans_fond.py <avec_fond.mp4> <sans_fond.mp4> <transcription.json> <plan.json> <plan_sortie.json>
        [--bande 1180,1600] [--espace 9]
- Pour chaque sous-titre du plan : image du milieu ; fond = pixels plus sombres de 15 que la vidéo sans fond ;
  lettres = blanc (lum > 200, peu de couleur) dans le fond, petits morceaux seulement (h <= 70, l <= 120).
- Lignes : séparées par au moins une rangée sans lettre ; mots : écart de plus de --espace px entre colonnes.
- Mots de la voix rangés dans chaque sous-titre (comme karaoke_fini.py) ; même nombre : heure de chaque mot,
  sinon heure à la lettre (largeur des mots)."""
import argparse, json, subprocess, numpy as np
from scipy import ndimage as ndi
P = argparse.ArgumentParser(); P.add_argument('avec'); P.add_argument('sans'); P.add_argument('trans'); P.add_argument('plan'); P.add_argument('sortie')
P.add_argument('--bande', default='1180,1600'); P.add_argument('--espace', type=int, default=9)
A = P.parse_args()
Y0, Y1 = map(int, A.bande.split(',')); W = 1080; HB = Y1 - Y0; FS = W * HB * 3
PL = json.load(open(A.plan)); FPS = float(PL['fps']); ST = PL['sous_titres']
ref = {}
for i, s in enumerate(ST): ref.setdefault((s['debut'] + s['fin']) // 2, []).append(i)
def flux(p): return subprocess.Popen(['ffmpeg', '-v', 'error', '-i', p, '-vf', f'crop={W}:{HB}:0:{Y0}', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], stdout=subprocess.PIPE)
fa, fb = flux(A.avec), flux(A.sans)
L = np.array([0.299, 0.587, 0.114], np.float32)
def mots(a, b):
    la, lb = a.astype(np.float32) @ L, b.astype(np.float32) @ L
    fond = ndi.binary_closing(lb - la > 15, iterations=3)
    fond = ndi.binary_fill_holes(fond)
    s_ = a.max(-1).astype(int) - a.min(-1)
    t = (la > 200) & (s_ < 45) & ndi.binary_erosion(fond, iterations=2) | ((la > 200) & (s_ < 45) & ndi.binary_dilation(fond, iterations=1) & ~fond)
    t &= ndi.binary_dilation(fond, iterations=2)
    lab, k = ndi.label(t, structure=np.ones((3, 3)))
    for j, sl in enumerate(ndi.find_objects(lab)):
        if sl is None: continue
        if sl[0].stop - sl[0].start > 70 or sl[1].stop - sl[1].start > 120: t[sl][lab[sl] == j + 1] = False
    rows = np.where(t.sum(1) > 0)[0]
    if len(rows) == 0: return []
    lig = []; a0 = p = rows[0]
    for r in rows[1:]:
        if r - p > 1: lig.append((a0, p)); a0 = r
        p = r
    lig.append((a0, p))
    # petits bouts de ligne (accents, points sur les i séparés) : rattachés à la ligne la plus proche
    vraies = [l for l in lig if l[1] - l[0] >= 14]
    if not vraies: return []
    for l in lig:
        if l in vraies: continue
        k_ = int(np.argmin([min(abs(l[0] - v[1]), abs(l[1] - v[0])) for v in vraies])); v = vraies[k_]
        vraies[k_] = (min(v[0], l[0]), max(v[1], l[1]))
    out = []
    for (r0, r1) in sorted(vraies):
        cols = np.where(t[r0:r1 + 1].any(0))[0]
        if len(cols) == 0: continue
        g = [[cols[0], cols[0]]]
        for c in cols[1:]:
            if c - g[-1][1] > A.espace: g.append([c, c])
            else: g[-1][1] = c
        out += [[int(c0), int(r0 + Y0), int(c1), int(r1 + Y0)] for c0, c1 in g if c1 - c0 >= 3 or t[r0:r1 + 1, c0:c1 + 1].sum() > 25]
    return out
boites = {}
n = 0
while True:
    a = fa.stdout.read(FS); b = fb.stdout.read(FS)
    if len(a) < FS or len(b) < FS: break
    if n in ref:
        m = mots(np.frombuffer(a, np.uint8).reshape(HB, W, 3), np.frombuffer(b, np.uint8).reshape(HB, W, 3))
        for i in ref[n]: boites[i] = m
    n += 1
def propre(s): return ''.join(ch for ch in s if ch.isalnum())
T = json.load(open(A.trans)); WD = [w for w in T.get('words', []) if propre(w.get('word', ''))]
for w in WD:
    w['s'], w['e'] = w['start'], w['end']; lim = 0.09 * max(1, len(propre(w['word']))) + 0.4
    if w['e'] - w['s'] > lim: w['s'] = w['e'] - lim
bornes = [(s['debut'] / FPS, (s['fin'] + 1) / FPS) for s in ST]; par = [[] for _ in ST]
for w in WD:
    ch = [max(0.0, min(w['e'], b1) - max(w['s'], b0)) for (b0, b1) in bornes]
    if ch and max(ch) > 0: par[int(np.argmax(ch))].append(w)
for i in range(len(ST) - 1):
    na, nb = len(boites.get(i, [])), len(boites.get(i + 1, []))
    if par[i] and len(par[i]) == na + 1 and len(par[i + 1]) == nb - 1: par[i + 1].insert(0, par[i].pop())
    elif par[i + 1] and len(par[i]) == na - 1 and len(par[i + 1]) == nb + 1: par[i].append(par[i + 1].pop(0))
plan = []
for i, s in enumerate(ST):
    mb, ww = boites.get(i, []), par[i]
    if not mb or not ww: continue
    t0, t1 = s['debut'] / FPS, (s['fin'] + 1) / FPS
    larg = np.array([m[2] - m[0] for m in mb], float)
    if len(ww) == len(mb):
        debuts = [w['s'] for w in ww]
    else:
        car = np.array([max(1, len(propre(w['word']))) for w in ww], float); cum = np.concatenate([[0], np.cumsum(car)])
        def heure(pos):
            k = int(np.clip(np.searchsorted(cum, pos, side='right') - 1, 0, len(ww) - 1))
            return ww[k]['s'] + np.clip((pos - cum[k]) / car[k], 0, 1) * (ww[k]['e'] - ww[k]['s'])
        fc = np.concatenate([[0], np.cumsum(larg)]) / larg.sum(); debuts = [heure(f * cum[-1]) for f in fc[:-1]]
    debuts[0] = t0
    ms = []
    for j, m in enumerate(mb):
        d = min(max(t0, debuts[j]), t1); f = min(t1, debuts[j + 1]) if j + 1 < len(debuts) else t1
        ms.append(dict(boite=m, t0=round(float(d), 3), t1=round(float(max(f, d)), 3)))
    plan.append(dict(debut=s['debut'], fin=s['fin'], mots=ms, n_mots_image=len(mb), n_mots_voix=len(ww), texte_voix=' '.join(w['word'].strip() for w in ww)))
json.dump(dict(fps=FPS, sous_titres=plan), open(A.sortie, 'w'), ensure_ascii=False)
ec = [s for s in plan if s['n_mots_image'] != s['n_mots_voix']]
print(f'{len(plan)} sous-titres, {sum(len(s["mots"]) for s in plan)} mots ; {len(ec)} où le nombre de mots image/voix diffère')
for s in ec: print(f"  {s['debut'] / FPS:6.1f} s : image {s['n_mots_image']} / voix {s['n_mots_voix']} : {s['texte_voix']}")
