#!/usr/bin/env python3
"""Plan du karaoké d'une vidéo finie, mots retrouvés PAR LA POLICE (v1, 03/12/2026, FB1464).

Les sous-titres de la vidéo de base ont été écrits par le rendu de la méthode avec une police et une mise en page connues
(fiche : rendu.sous_titres = police, taille, y, largeur, max_car_ligne ; texte : fiche.lignes). Pour chaque phrase
affichée, on écrit à nouveau les morceaux possibles du texte (suites de mots d'une ligne de la fiche) avec cette police,
et on garde celui qui recouvre le mieux les lettres vues à l'image. Les boîtes des mots sont alors exactes, même quand
une main, la craie ou le flacon cache une partie de la phrase (avant : boîtes coupées « lo|urdes », « c|irculation »).

    python3 mots_par_police.py <avec_fond.mp4> <sans_fond.mp4> <fiche.json> <transcription.json> <plan.json>

avec_fond : la même vidéo avec un fond sombre derrière les sous-titres (sert à trouver les lettres du sous-titre) ;
sans_fond : la vidéo de base (sous-titres blancs, ombre noire) ; transcription : Groq/Whisper avec les mots (words).
Sortie : même plan que mots_dans_fond.py (fps, sous_titres[debut, fin, mots[boite, t0, t1]]) pour
outils/rendu-1080/fond_sombre_fini.py --karaoke.
"""
import argparse, difflib, json, re, subprocess, sys, unicodedata
import numpy as np
from scipy import ndimage as ndi
from PIL import Image, ImageDraw, ImageFont

P = argparse.ArgumentParser()
P.add_argument('avec'); P.add_argument('sans'); P.add_argument('fiche'); P.add_argument('trans'); P.add_argument('sortie')
P.add_argument('--bande', default='1180,1600')
P.add_argument('--decalage', type=float, default=0, help="secondes retirées aux heures de la fiche (essai sur un extrait)")
P.add_argument('--score-min', type=float, default=0.55, help='en dessous : phrase non reconnue, laissée sans karaoké')
A = P.parse_args()
Y0, Y1 = (int(v) for v in A.bande.split(','))
HB = Y1 - Y0
L = np.array([0.299, 0.587, 0.114], np.float32)


def sonde(p):
    r = subprocess.run(['ffprobe', '-v', 'error', '-select_streams', 'v:0', '-show_entries', 'stream=width,height,r_frame_rate',
                        '-of', 'csv=p=0', p], capture_output=True, text=True).stdout.strip().split(',')
    a, b = r[2].split('/'); return int(r[0]), int(r[1]), float(a) / float(b)


W, H, FPS = sonde(A.sans)
FS = W * HB * 3
lec = lambda p: subprocess.Popen(['ffmpeg', '-v', 'error', '-i', p, '-vf', f'crop={W}:{HB}:0:{Y0}', '-f', 'rawvideo',
                                  '-pix_fmt', 'rgb24', '-'], stdout=subprocess.PIPE, bufsize=FS * 2)
fa, fb = lec(A.avec), lec(A.sans)

# ---------------------------------------------------------------- mise en page des sous-titres de la vidéo de base
F = json.load(open(A.fiche))
ST_ = F['rendu']['sous_titres']
TAILLE, YC, LARG = ST_.get('taille', 36), ST_.get('y', int(H * 0.8)), ST_.get('largeur', 600)
MAXL = ST_.get('max_car_ligne', 30); INTER = ST_.get('interligne', 1.28)
FONTE = ST_.get('police') or '/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf'
_pol = {}


def police(t):
    if t not in _pol: _pol[t] = ImageFont.truetype(FONTE, int(t))
    return _pol[t]


def coupe(txt, m):  # comme le rendu de la méthode : 2 lignes équilibrées
    if len(txt) <= m: return [txt]
    ws = txt.split(); best = None
    if len(ws) < 2: return [txt]
    for i in range(1, len(ws)):
        a, b = ' '.join(ws[:i]), ' '.join(ws[i:]); sc = abs(len(a) - len(b)) + (6 if len(a) > m + 4 or len(b) > m + 4 else 0)
        if best is None or sc < best[0]: best = (sc, [a, b])
    return best[1]


def mise_en_page(txt):
    """masque des lettres (bande) et boîtes des mots, comme texte_ombre (ancre au milieu, x = W/2)."""
    lignes = coupe(txt, MAXL); t = TAILLE; f = police(t)
    while max(f.getlength(l) for l in lignes) > LARG and t > 18: t -= 1; f = police(t)
    lh = int(t * INTER); y0 = YC - lh * (len(lignes) - 1) / 2
    im = Image.new('L', (W, HB)); d = ImageDraw.Draw(im); boites = []
    for k, l in enumerate(lignes):
        yy = y0 + k * lh - Y0; xl = W / 2 - f.getlength(l) / 2; ws = l.split(' ')
        d.text((W / 2, yy), l, font=f, fill=255, anchor='mm')
        for j, w in enumerate(ws):
            x = xl + (f.getlength(' '.join(ws[:j]) + ' ') if j else 0)
            b = d.textbbox((x, yy), w, font=f, anchor='lm'); boites.append([int(b[0]), int(b[1]), int(np.ceil(b[2])), int(np.ceil(b[3]))])
    return np.asarray(im) > 100, boites


# ---------------------------------------------------------------- lettres du sous-titre à l'image (comme mots_dans_fond.py)
def lettres(a, b):
    la, lb = a.astype(np.float32) @ L, b.astype(np.float32) @ L
    fond = ndi.binary_fill_holes(ndi.binary_closing(lb - la > 15, iterations=3))
    s_ = a.max(-1).astype(int) - a.min(-1)
    t = (la > 200) & (s_ < 45) & ndi.binary_dilation(fond, iterations=2)
    lab, k = ndi.label(t, structure=np.ones((3, 3)))
    noir = ndi.maximum_filter((lb < 45).astype(np.uint8), size=11).astype(bool)
    for j, sl in enumerate(ndi.find_objects(lab)):
        if sl is None: continue
        c = lab[sl] == j + 1
        if sl[0].stop - sl[0].start > 70 or sl[1].stop - sl[1].start > 120 or (noir[sl] & c).sum() < 0.5 * c.sum():
            t[sl][c] = False
    return t


segs = []; cur = None; n = 0
def fin_seg():
    if cur and cur['fin'] - cur['debut'] >= 2: segs.append(cur)
while True:
    a = fa.stdout.read(FS); b = fb.stdout.read(FS)
    if len(a) < FS or len(b) < FS: break
    t = lettres(np.frombuffer(a, np.uint8).reshape(HB, W, 3), np.frombuffer(b, np.uint8).reshape(HB, W, 3))
    nb = int(t.sum()); sig = t[::3, ::3]
    if nb < 150:
        fin_seg(); cur = None
    elif cur is not None and (sig & cur['sig']).sum() >= 0.6 * (sig | cur['sig']).sum():
        cur['fin'] = n
        if nb > cur['nb']: cur.update(nb=nb, sig=sig, t=t)
    else:
        fin_seg(); cur = dict(debut=n, fin=n, nb=nb, sig=sig, t=t)
    n += 1
    if n % 1000 == 0: print('image', n, flush=True)
fin_seg()

# ---------------------------------------------------------------- quel morceau du texte est affiché
def propre(s):
    s = unicodedata.normalize('NFD', s.lower().replace('’', "'"))
    return ''.join(ch for ch in s if ch.isalnum() and not unicodedata.combining(ch))


MOTS = []  # (ligne, mot, fenêtre)
for li, l in enumerate(F['lignes']):
    for w in l['texte'].split():
        MOTS.append((li, w, l.get('debut', 0.0) - A.decalage, l.get('fin_fenetre', l.get('fin', 1e9)) - A.decalage))
CACHE = {}


plan = []; nonvus = []
for sg in segs:
    t0, t1 = sg['debut'] / FPS, (sg['fin'] + 1) / FPS
    O = sg['t']  # F1 entre lettres vues (O) et lettres écrites (R), chacune tolérée à 2 px près
    idx = [i for i, m in enumerate(MOTS) if m[2] - 1.5 <= t1 and m[3] + 1.5 >= t0]
    essais = []
    for i in idx:
        for j in range(i, min(i + 9, len(MOTS))):
            if MOTS[j][0] != MOTS[i][0]: break  # un sous-titre ne mélange pas deux lignes de la fiche
            txt = ' '.join(m[1] for m in MOTS[i:j + 1])
            if len(txt) > 2 * MAXL + 8: break
            if txt not in CACHE:
                R, bx = mise_en_page(txt); CACHE[txt] = (R, ndi.binary_dilation(R, iterations=2), bx)
            essais.append((i, j, txt))
    Od = ndi.binary_dilation(O, iterations=2); nO = max(1, int(O.sum()))

    def note(txt, dy, dx, detail=False, O=O, Od=Od, nO=nO):  # valeurs de CETTE phrase (gardée pour la voisine)
        R, Rd, _ = CACHE[txt]
        if dy or dx: R, Rd = np.roll(R, (dy, dx), (0, 1)), np.roll(Rd, (dy, dx), (0, 1))
        nR = R.sum()
        if not nR: return (0.0, 0.0, 0.0) if detail else 0.0
        rap = (R & Od).sum() / nR; pre = (O & Rd).sum() / nO
        f1 = 0.0 if rap + pre == 0 else 2 * rap * pre / (rap + pre)
        return (f1, rap, pre) if detail else f1
    sg['note'] = note
    notes = sorted(((note(e[2], 0, 0), e) for e in essais), key=lambda v: -v[0])[:3]
    best = (0, None)
    for _, (i, j, txt) in notes:  # léger décalage possible (arrondis) : ±2 px pour les 3 meilleurs
        for dy in (-2, 0, 2):
            for dx in (-2, 0, 2):
                sc = note(txt, dy, dx)
                if sc > best[0]: best = (sc, (i, j, txt, [[b[0] + dx, b[1] + dy, b[2] + dx, b[3] + dy] for b in CACHE[txt][2]]))
    sg['best'] = best

# phrase à moitié cachée (main, flacon) : si sa voisine a été bien lue et que tout ce qu'on voit ici en fait partie,
# c'est la même phrase (« c'est | Betalia. » caché par la main lu « confiance, », FB1464 2:43)
for k, sg in enumerate(segs):
    if sg['best'][0] >= 0.9: continue
    for v in (k - 1, k + 1):
        if not 0 <= v < len(segs) or segs[v]['best'][0] < 0.95 or abs(segs[v]['debut'] - sg['debut']) > 60: continue
        i, j, txt, bxv = segs[v]['best'][1]
        for dy in (-2, 0, 2):
            for dx in (-2, 0, 2):
                f1, rap, pre = sg['note'](txt, dy, dx, True)
                if pre >= 0.95 and rap >= 0.25 and pre > sg['best'][0]:
                    sg['best'] = (max(sg['best'][0], A.score_min), (i, j, txt, [[b[0] + dx, b[1] + dy, b[2] + dx, b[3] + dy] for b in CACHE[txt][2]]))
                    sg['voisine'] = True
for sg in segs:
    best = sg['best']; t0 = sg['debut'] / FPS
    if best[1] is None or best[0] < A.score_min:
        nonvus.append((round(t0, 2), round(float(best[0]), 2), best[1][2] if best[1] else '')); continue
    sc, (i, j, txt, bx) = best
    plan.append(dict(debut=sg['debut'], fin=sg['fin'], texte=txt, score=round(float(sc), 3), i=i, j=j,
                     boites=[[b[0], b[1] + Y0, b[2], b[3] + Y0] for b in bx]))

# ---------------------------------------------------------------- heure de chaque mot : la voix (Groq), mots appariés
T = json.load(open(A.trans)); WD = [w for w in T.get('words', []) if propre(w.get('word', ''))]
for w in WD:
    w['s'], w['e'] = float(w['start']), float(w['end']); lim = 0.09 * max(1, len(propre(w['word']))) + 0.4
    if w['e'] - w['s'] > lim: w['s'] = w['e'] - lim
ecarts = 0
for p in plan:
    t0, t1 = p['debut'] / FPS, (p['fin'] + 1) / FPS
    mots = [m[1] for m in MOTS[p['i']:p['j'] + 1]]
    voix = [w for w in WD if w['e'] > t0 - 0.25 and w['s'] < t1 + 0.1]
    a, b = [propre(m) for m in mots], [propre(w['word']) for w in voix]
    deb = [None] * len(mots)
    for blk in difflib.SequenceMatcher(None, a, b, autojunk=False).get_matching_blocks():
        for k in range(blk.size): deb[blk.a + k] = voix[blk.b + k]['s']
    if any(d is None for d in deb): ecarts += 1
    # mots non entendus (chiffres « 1100 mg » écrits en lettres…) : heure répartie par lettres entre leurs voisins connus
    cum = np.concatenate([[0], np.cumsum([max(1, len(x)) for x in a])]); nm = len(mots)
    fin_voix = min(t1, max([w['e'] for w in voix], default=t1))
    k = 0
    while k < nm:
        if deb[k] is not None: k += 1; continue
        e = k
        while e < nm and deb[e] is None: e += 1
        ca, ga = (cum[k - 1], deb[k - 1]) if k else (0, t0)
        cb, gb = (cum[e], deb[e]) if e < nm else (cum[nm], max(ga, fin_voix))
        for q in range(k, e): deb[q] = ga + (gb - ga) * (cum[q] - ca) / max(1, cb - ca)
        k = e
    for q in range(1, nm): deb[q] = max(deb[q], deb[q - 1])
    ms = []
    for q, bx in enumerate(p['boites']):
        d = min(max(t0, deb[q]), t1); f = min(t1, deb[q + 1]) if q + 1 < len(deb) else t1
        ms.append(dict(mot=mots[q], boite=bx, t0=round(float(d), 3), t1=round(float(max(f, d)), 3)))
    # signe seul (« : », « ! », « – ») : collé au mot d'avant (« semaines : » : le « : » clignotait en rose, FB1464 1:50)
    k = 0
    while k < len(ms) and len(ms) > 1:
        if propre(ms[k]['mot']):
            k += 1; continue
        m = ms.pop(k); v = ms[k - 1] if k else ms[0]
        v['boite'] = [min(v['boite'][0], m['boite'][0]), min(v['boite'][1], m['boite'][1]),
                      max(v['boite'][2], m['boite'][2]), max(v['boite'][3], m['boite'][3])]
        if k: v['t1'] = m['t1']; v['mot'] += ' ' + m['mot']
        else: v['t0'] = m['t0']; v['mot'] = m['mot'] + ' ' + v['mot']
    p['mots'] = ms
    for c in ('i', 'j', 'boites'): p.pop(c)
# presents : toutes les phrases vues à l'image, lues ou non (le fond serré n'est pas posé là où il n'y a aucun texte)
json.dump(dict(fps=FPS, sous_titres=plan, presents=[[sg['debut'], sg['fin']] for sg in segs]), open(A.sortie, 'w'), ensure_ascii=False)
print(f'{len(segs)} phrases à l\'image, {len(plan)} reconnues ({sum(len(p["mots"]) for p in plan)} mots), '
      f'{ecarts} avec un mot non entendu (heure répartie par lettres)')
print('scores les plus bas :', sorted((p['score'], round(p['debut'] / FPS, 1), p['texte']) for p in plan)[:8])
if nonvus: print('non reconnues (sans karaoké) :', nonvus)
