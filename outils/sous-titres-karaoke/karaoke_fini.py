"""Prépare le karaoké sur une vidéo DÉJÀ FINIE (sous-titres blancs déjà incrustés, sur fond sombre) :
repère chaque sous-titre et ses mots dans l'image, puis l'instant où chaque mot est dit (transcription avec l'heure de chaque mot).
Usage : python3 karaoke_fini.py <finie.mp4> <transcription_verbose.json> <plan.json> [--bande 1050,1700] [--titre-hauteur 50]
Écrit plan.json : {"fps", "sous_titres": [{"debut", "fin", "mots": [{"boite": [x0,y0,x1,y1], "t0", "t1"}]}], "titres": {image: niveau}}
Les grandes lettres (titres, hauteur >= --titre-hauteur) ne sont pas des sous-titres : elles vont dans "titres" (niveau de blanc, pour un fond qui suit le fondu)."""
import argparse, json, subprocess, numpy as np
from scipy import ndimage as ndi
P = argparse.ArgumentParser(); P.add_argument('finie'); P.add_argument('transcription'); P.add_argument('plan')
P.add_argument('--bande', default='1050,1700'); P.add_argument('--titre-hauteur', type=int, default=50)
P.add_argument('--titre-boite', default='300,1110,780,1250'); P.add_argument('--zone-sous-titres', default='1275,1445', help='haut des lignes de sous-titres (y), le reste de la bande est ignoré (cartes, écrans, fin)'); P.add_argument('--fps', type=float, default=30); P.add_argument('--images', type=int, default=0)
A = P.parse_args()
Y0, Y1 = map(int, A.bande.split(',')); W = 1080; HB = Y1 - Y0; FS = W * HB * 3
tx0, ty0, tx1, ty1 = map(int, A.titre_boite.split(',')); ZS0, ZS1 = map(int, A.zone_sous_titres.split(','))
p = subprocess.Popen(['ffmpeg', '-v', 'error', '-i', A.finie, '-vf', f'crop={W}:{HB}:0:{Y0}', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], stdout=subprocess.PIPE)
S8 = np.ones((3, 3))
def analyse(f):
    a = f.astype(np.int32); lum = (299 * a[..., 0] + 587 * a[..., 1] + 114 * a[..., 2]) // 1000; sat = a.max(-1) - a.min(-1)
    t = (lum > 190) & (sat < 50) & ndi.maximum_filter(lum < 60, size=9)
    lab, k = ndi.label(t, structure=S8); sl = ndi.find_objects(lab)
    titre = np.zeros_like(t)
    for i, s in enumerate(sl):
        if s is None: continue
        h = s[0].stop - s[0].start
        if h >= A.titre_hauteur: titre[s][lab[s] == i + 1] = True; t[s][lab[s] == i + 1] = False
    # niveau du titre : blanc des grandes lettres dans la boîte du titre
    tb = np.zeros_like(titre); tb[max(0, ty0 - Y0):ty1 - Y0, tx0:tx1] = True; titre &= tb
    niv = 0.0
    if titre.sum() > 300:
        niv = float(np.percentile(lum[titre], 90)) / 255
    return t, niv, lum, sat
def ponctuation(sub):
    # signe étroit dont la partie la plus basse est un petit point (« ? », « ! », « : ») ; « à », « a », « y » ont une vraie lettre en bas
    if sub.shape[1] > 28: return False
    lab, k = ndi.label(sub, structure=S8)
    if k == 0: return False
    sl = ndi.find_objects(lab); bas = max(sl, key=lambda q: q[0].stop)
    return (bas[0].stop - bas[0].start) <= 12 and (bas[1].stop - bas[1].start) <= 14
def mots(t):
    rows = np.where(t.sum(1) > 0)[0]
    if len(rows) == 0: return []
    lignes = []; a = rows[0]; b = rows[0]
    for r in rows[1:]:
        if r - b > 8: lignes.append((a, b)); a = r
        b = r
    lignes.append((a, b)); out = []
    for (a, b) in lignes:
        if b - a < 12 or not (ZS0 <= a + Y0 <= ZS1): continue
        cols = np.where(t[a:b + 1].any(0))[0]
        if len(cols) == 0: continue
        grp = [[cols[0], cols[0]]]
        for c in cols[1:]:
            if c - grp[-1][1] > 8: grp.append([c, c])
            else: grp[-1][1] = c
        ws = []
        for c0, c1 in grp:
            if ws and ponctuation(t[a:b + 1, c0:c1 + 1]):  # « ? », « ! », « : » séparés par une espace (typographie française) : collés au mot d'avant
                ws[-1][2] = c1
            else: ws.append([c0, a + Y0, c1, b + Y0])
        out += ws
    return out
fr = []; n = 0
while True:
    b = p.stdout.read(FS)
    if len(b) < FS or (A.images and n >= A.images): break
    if n % 1000 == 0: print('image', n, flush=True)
    f = np.frombuffer(b, np.uint8).reshape(HB, W, 3)
    t, niv, _, _ = analyse(f)
    t[:max(0, ZS0 - Y0 - 10)] = False; t[ZS1 - Y0 + 70:] = False
    nb = int(t.sum())
    sig = t[::4, ::4].copy() if nb > 150 else None
    fr.append((n, nb, sig, niv, t if nb > 150 else None)); n += 1
    # on garde t seulement pour le choix des mots (mémoire : on le jette plus bas)
    if len(fr) > 3 and fr[-4][4] is not None: fr[-4] = fr[-4][:4] + (mots(fr[-4][4]),)
for i in range(max(0, len(fr) - 3), len(fr)):
    if fr[i][4] is not None and not isinstance(fr[i][4], list): fr[i] = fr[i][:4] + (mots(fr[i][4]),)
# segments : même sous-titre tant que le masque des lettres reste le même
segs = []; cur = None
for (n, nb, sig, niv, ws) in fr:
    if sig is None:
        if cur: segs.append(cur); cur = None
        continue
    if cur is not None:
        inter = np.logical_and(cur['sig'], sig).sum(); uni = np.logical_or(cur['sig'], sig).sum()
        if uni and inter / uni >= 0.7:
            cur['fin'] = n
            if nb > cur['nb']: cur.update(nb=nb, mots=ws)
            continue
        segs.append(cur)
    cur = dict(debut=n, fin=n, nb=nb, sig=sig, mots=ws)
if cur: segs.append(cur)
# heure de chaque mot (transcription) -> horloge par lettre
def propre(s): return ''.join(ch for ch in s if ch.isalnum())
T = json.load(open(A.transcription)); WD = [w for w in T.get('words', []) if propre(w.get('word', ''))]  # « et » seuls : pas des mots
for w in WD:
    w['s'], w['e'] = w['start'], w['end']; lim = 0.09 * max(1, len(propre(w['word']))) + 0.4
    if w['e'] - w['s'] > lim: w['s'] = w['e'] - lim  # Whisper étire parfois un mot sur un silence
bornes = [(s_['debut'] / A.fps, (s_['fin'] + 1) / A.fps) for s_ in segs]; par = [[] for _ in segs]
for w in WD:
    ch = [max(0.0, min(w['e'], b1) - max(w['s'], b0)) for (b0, b1) in bornes]
    if ch and max(ch) > 0: par[int(np.argmax(ch))].append(w)
for i in range(len(segs) - 1):  # un mot rangé dans le sous-titre voisin : le rendre quand les deux comptes s'en trouvent justes
    a_, b_ = segs[i], segs[i + 1]; na, nb = len(a_['mots'] or []), len(b_['mots'] or [])
    if par[i] and len(par[i]) == na + 1 and len(par[i + 1]) == nb - 1: par[i + 1].insert(0, par[i].pop())
    elif par[i + 1] and len(par[i]) == na - 1 and len(par[i + 1]) == nb + 1: par[i].append(par[i + 1].pop(0))
plan = []
for s, ww in zip(segs, par):
    t0, t1 = s['debut'] / A.fps, (s['fin'] + 1) / A.fps
    if not s['mots'] or not ww: continue  # aucun mot entendu : pas un sous-titre parlé, pas de karaoké
    larg = np.array([m[2] - m[0] for m in s['mots']], float)
    if not ww:  # pas de mot entendu : lettres réparties sur toute la durée
        fc = np.concatenate([[0], np.cumsum(larg)]) / larg.sum(); debuts = list(t0 + fc[:-1] * (t1 - t0)); fin_parole = t1
    elif len(ww) == len(s['mots']):
        debuts = [w['s'] for w in ww]; fin_parole = min(t1, ww[-1]['e'] + 0.15)
    else:
        car = np.array([max(1, len(propre(w['word']))) for w in ww], float); cum = np.concatenate([[0], np.cumsum(car)])
        def heure(pos):  # position en lettres -> instant
            k = int(np.clip(np.searchsorted(cum, pos, side='right') - 1, 0, len(ww) - 1))
            fr_ = (pos - cum[k]) / car[k]; return ww[k]['s'] + np.clip(fr_, 0, 1) * (ww[k]['e'] - ww[k]['s'])
        fcum = np.concatenate([[0], np.cumsum(larg)]) / larg.sum()
        debuts = [heure(f * cum[-1]) for f in fcum[:-1]]; fin_parole = min(t1, ww[-1]['e'] + 0.15)
    debuts[0] = t0  # le 1er mot s'allume dès que le sous-titre apparaît
    ms = []
    for i, m in enumerate(s['mots']):
        d = min(max(t0, debuts[i]), t1); f = min(t1, debuts[i + 1]) if i + 1 < len(debuts) else t1  # le dernier mot reste allumé jusqu'à la fin du sous-titre (comme MB1470)
        ms.append(dict(boite=[int(v) for v in m], t0=round(float(d), 3), t1=round(float(max(f, d)), 3)))
    plan.append(dict(debut=s['debut'], fin=s['fin'], mots=ms, n_mots_image=len(s['mots']), n_mots_voix=len(ww), texte_voix=' '.join(w['word'].strip() for w in ww)))
titres = {n: round(niv, 3) for (n, nb, sig, niv, ws) in fr if niv > 0}
json.dump(dict(fps=A.fps, sous_titres=plan, titres=titres), open(A.plan, 'w'), ensure_ascii=False)
ecart = sum(1 for s in plan if s['n_mots_image'] != s['n_mots_voix'])
print(f'{len(fr)} images ; {len(plan)} sous-titres avec karaoké ({sum(len(s["mots"]) for s in plan)} mots) ; {ecart} où le nombre de mots image/voix diffère ; titres sur {len(titres)} images')
