"""Karaoké sur une vidéo à fond sombre (fond_sombre_fini.py) : trouve chaque sous-titre et ses mots en ne regardant QUE
les lettres posées dans le fond sombre (comparaison avec la même vidéo sans fond) : la craie, la main et le flacon ne
sont plus pris pour des mots ni pour un changement de sous-titre, et deux lignes serrées ne sont plus collées (FB1464).
Usage : python3 mots_dans_fond.py <avec_fond.mp4> <sans_fond.mp4> <transcription.json> <plan_sortie.json>
        [--bande 1180,1600] [--espace 9]
- Fond = pixels plus sombres de 15 que la vidéo sans fond ; lettres = blanc (lum > 200, peu de couleur) dans le fond.
- Sous-titre : suite d'images aux mêmes lettres (recouvrement >= 0,6) ; mots pris sur l'image la plus complète.
- Lignes : centres des vraies lettres groupés ; mots : écart de plus de --espace px.
- Mots de la voix rangés dans le sous-titre où ils sont dits ; même nombre : heure de chaque mot, sinon heure à la lettre.
Sortie : plan pour fond_sombre_fini.py --karaoke (fps, sous_titres : debut, fin, mots : boite, t0, t1)."""
import argparse, json, subprocess, numpy as np
from scipy import ndimage as ndi
P = argparse.ArgumentParser(); P.add_argument('avec'); P.add_argument('sans'); P.add_argument('trans'); P.add_argument('sortie')
P.add_argument('--bande', default='1180,1600'); P.add_argument('--espace', type=int, default=9); P.add_argument('--fps', type=float, default=0)
A = P.parse_args()
Y0, Y1 = map(int, A.bande.split(',')); W = 1080; HB = Y1 - Y0; FS = W * HB * 3
r = json.loads(subprocess.run(['ffprobe', '-v', 'error', '-select_streams', 'v', '-show_entries', 'stream=r_frame_rate', '-of', 'json', A.sans], capture_output=True, text=True).stdout)['streams'][0]['r_frame_rate']
FPS = A.fps or (int(r.split('/')[0]) / int(r.split('/')[1]))
def flux(p): return subprocess.Popen(['ffmpeg', '-v', 'error', '-i', p, '-vf', f'crop={W}:{HB}:0:{Y0}', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], stdout=subprocess.PIPE)
fa, fb = flux(A.avec), flux(A.sans)
L = np.array([0.299, 0.587, 0.114], np.float32)
def lettres(a, b):
    la, lb = a.astype(np.float32) @ L, b.astype(np.float32) @ L
    fond = ndi.binary_fill_holes(ndi.binary_closing(lb - la > 15, iterations=3))
    s_ = a.max(-1).astype(int) - a.min(-1)
    t = (la > 200) & (s_ < 45) & ndi.binary_dilation(fond, iterations=2)
    lab, k = ndi.label(t, structure=np.ones((3, 3)))
    # une lettre de sous-titre a son contour noir (vidéo sans fond) ; une lettre de l'étiquette du flacon est blanche
    # sur rose, sans contour : elle n'est pas un mot (« par jour, » sur le flacon coupé en 4 mots, FB1464 2:48)
    noir = ndi.maximum_filter((lb < 45).astype(np.uint8), size=11).astype(bool)
    for j, sl in enumerate(ndi.find_objects(lab)):
        if sl is None: continue
        c = lab[sl] == j + 1
        if sl[0].stop - sl[0].start > 70 or sl[1].stop - sl[1].start > 120 or (noir[sl] & c).sum() < 0.5 * c.sum():
            t[sl][c] = False
    return t
def disposition(t):
    """Lignes : centres des vraies lettres (hauteur >= 18) groupés (écart > 25 px = autre ligne), accents et points
    rattachés à la ligne la plus proche (deux lignes serrées ne se collent plus) ; mots : écart > --espace px."""
    lab, k = ndi.label(t)
    if not k: return []
    comp = [(q[0].start, q[0].stop - 1, q[1].start, q[1].stop - 1) for q in ndi.find_objects(lab) if q is not None]
    coeur = sorted((c[0] + c[1]) / 2 for c in comp if c[1] - c[0] + 1 >= 18)
    if not coeur: return []
    cs = [[coeur[0]]]
    for c in coeur[1:]:
        if c - cs[-1][-1] > 25: cs.append([c])
        else: cs[-1].append(c)
    cl = [float(np.mean(c)) for c in cs]; lignes = [[] for _ in cl]
    for c in comp:  # loin de toute ligne (bas du flacon, trait de craie sous le fond) : pas une lettre
        d = [abs((c[0] + c[1]) / 2 - y) for y in cl]
        if min(d) <= 30 and c[1] - c[0] + 1 <= 60: lignes[int(np.argmin(d))].append(c)
    out = []
    for lg in lignes:
        lg.sort(key=lambda c: c[2]); ms = []
        for c in lg:
            if ms and c[2] - ms[-1][2] <= A.espace: m = ms[-1]; ms[-1] = [min(m[0], c[2]), min(m[1], c[0]), max(m[2], c[3]), max(m[3], c[1])]
            else: ms.append([c[2], c[0], c[3], c[1]])
        out += [[int(m[0]), int(m[1] + Y0), int(m[2]), int(m[3] + Y0)] for m in ms if (m[2] - m[0] >= 10 or m[3] - m[1] >= 12)]
    return out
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
        if nb > cur['nb']: cur.update(nb=nb, sig=sig)
    else:
        fin_seg(); cur = dict(debut=n, fin=n, nb=nb, sig=sig, dispo=[])
    if cur is not None and (n - cur['debut']) % 2 == 0: cur['dispo'].append(disposition(t))
    n += 1
    if n % 1000 == 0: print('image', n, flush=True)
fin_seg()
# mots d'un sous-titre : le nombre de mots le plus fréquent sur ses images (une main, la craie ou le flacon qui passe
# n'ajoute un « mot » que sur quelques images), boîtes de l'image du milieu qui a ce nombre
ST = segs; boites = {}
for i, sg in enumerate(segs):
    ds = [d for d in sg['dispo'] if d]
    if not ds: boites[i] = []; continue
    nbs = [len(d) for d in ds]; mode = max(set(nbs), key=lambda v: (nbs.count(v), -v))
    bons = [d for d in ds if len(d) == mode]; boites[i] = bons[len(bons) // 2]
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
    # un mot coupé en deux à l'image (« tra|îne » : trait de craie qui le traverse, FB1464 3:07) : 1 boîte de trop
    # par rapport à la voix -> on recolle la paire dont le collage fait le mieux coller largeurs et nombres de lettres,
    # seulement si ça colle vraiment (sinon c'est la voix qui manque un mot, comme « froid, » dit plus tard)
    mb = [list(m) for m in mb]
    # même sous-titre coupé en deux morceaux (main qui passe) : les mots déjà dits dans le morceau d'avant comptent
    # (« froid, » seul face aux 5 mots de « Betterave pure pressée à froid, », FB1464 2:46)
    if i > 0 and len(ww) < len(mb) and par[i - 1] and ST[i]['debut'] - ST[i - 1]['fin'] <= 3:
        pb = boites.get(i - 1, [])
        touche = lambda u, v: min(u[2], v[2]) > max(u[0], v[0]) and min(u[3], v[3]) > max(u[1], v[1])
        if pb and len(par[i - 1]) + len(ww) == len(mb) and all(any(touche(u, v) for v in mb) for u in pb):
            ww = par[i - 1] + ww
    if i + 1 < len(ST) and len(ww) < len(mb) and par[i + 1] and ST[i + 1]['debut'] - ST[i]['fin'] <= 3:
        pb = boites.get(i + 1, [])
        touche = lambda u, v: min(u[2], v[2]) > max(u[0], v[0]) and min(u[3], v[3]) > max(u[1], v[1])
        if pb and len(par[i + 1]) + len(ww) == len(mb) and all(any(touche(u, v) for v in pb) for u in mb):
            ww = ww + par[i + 1]  # et ceux du morceau d'après (« froid, » pas encore dit : pas en couleur trop tôt)
    if len(mb) == len(ww) + 1 and len(ww) >= 2:
        car = np.cumsum([max(1, len(propre(w['word']))) for w in ww])[:-1] / sum(max(1, len(propre(w['word']))) for w in ww)
        def ecart(bs):
            l = np.cumsum([q[2] - q[0] for q in bs])[:-1] / sum(q[2] - q[0] for q in bs)
            return float(np.abs(l - car).max())
        essais = []
        for j in range(len(mb) - 1):
            if min(mb[j][3], mb[j + 1][3]) - max(mb[j][1], mb[j + 1][1]) > 5 and mb[j + 1][0] > mb[j][0]:
                m, q = mb[j], mb[j + 1]
                nb_ = mb[:j] + [[min(m[0], q[0]), min(m[1], q[1]), max(m[2], q[2]), max(m[3], q[3])]] + mb[j + 2:]
                essais.append((ecart(nb_), j, nb_))
        if essais and min(essais)[0] < 0.06: mb = min(essais)[2]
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
