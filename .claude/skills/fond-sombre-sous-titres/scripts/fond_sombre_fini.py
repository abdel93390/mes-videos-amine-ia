"""Fond sombre arrondi derrière les sous-titres d'une vidéo DÉJÀ FINIE (sous-titres français incrustés),
pour cacher le flou laissé par l'effacement des anciens sous-titres, sans le dossier de travail.

- Les sous-titres français de la vidéo finie restent tels quels (mêmes mots, même moment) : seuls leurs
  pixels blancs sont gardés ; leur ombre floue et le fond baveux passent sous le fond sombre.
  Un sous-titre est reconnu à son ombre noire décalée en bas à droite (la craie n'en a pas).
- Avec --origine (la pub d'origine, par ex. la moitié gauche d'une vidéo de comparaison, même nombre
  d'images), les anciens sous-titres sont repérés pour que le fond couvre aussi leur zone effacée ;
  un ancien sous-titre qui reste affiché après le français (2 s au plus) garde le fond et le dernier texte.
- Une seule compression (crf 18), le son est copié.

Usage :
  python3 fond_sombre_fini.py finie.mp4 sortie.mp4 [--origine comp.mp4 --origine-crop 540:960:0:0]
                              [--bande 1180,1560] [--opacite 0.8] [--apercu 30,150 --dossier-apercu dir]
"""
import sys, os, json, argparse, subprocess
from fractions import Fraction
from collections import deque
import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage as ndi

VERSION = 11
p = argparse.ArgumentParser()
p.add_argument('finie'); p.add_argument('sortie')
p.add_argument('--origine', help="vidéo de la pub d'origine (même nombre d'images)")
p.add_argument('--origine-crop', default=None, help='w:h:x:y de la pub d\'origine dans cette vidéo (ex. 540:960:0:0)')
p.add_argument('--bande', default='1180,1560', help='y0,y1 (en 1080x1920) de la bande des sous-titres')
p.add_argument('--opacite', type=float, default=0.8)
p.add_argument('--prolonge', type=int, default=0, help="images au plus où le fond (et le dernier texte) restent après le sous-titre français ; 0 conseillé (sinon un vieux texte reste affiché)")
p.add_argument('--fond-sur-produit', action='store_true', help="fond serré derrière le texte même quand il est posé sur le produit")
p.add_argument('--combler', type=float, default=0,
               help="secondes : trou entre deux phrases comblé (fond vide) si l'ancien sous-titre y était ; 0 = non "
                    "(FB1464 : un fond vide cachait le dessin à la craie) ; 0.5 pour MYBEET (zone effacée visible sinon)")
p.add_argument('--apercu', help='secondes séparées par des virgules : images avant | après, sans rendre la vidéo')
p.add_argument('--dossier-apercu', default='.')
p.add_argument('--crf', type=int, default=18)
A = p.parse_args()
B0, B1 = (int(v) for v in A.bande.split(','))
W, H = 1080, 1920
BH = B1 - B0


def sonde(path):
    r = subprocess.run(['ffprobe', '-v', 'error', '-select_streams', 'v:0', '-show_entries', 'stream=width,height,r_frame_rate',
                        '-of', 'csv=p=0', path], capture_output=True, text=True).stdout.strip().split(',')
    return int(r[0]), int(r[1]), r[2]


# cadence de la vidéo finie (24 pour FB1464, 30 pour MYBEET) : jamais supposée, sinon l'image se décale du son (v10)
RATE = sonde(A.finie)[2]
FPS = float(Fraction(RATE))


def images(path, vf, w, h):
    pr = subprocess.Popen(['ffmpeg', '-v', 'error', '-i', path, '-vf', vf, '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'],
                          stdout=subprocess.PIPE, bufsize=w * h * 3 * 4)
    n = w * h * 3
    while True:
        b = pr.stdout.read(n)
        if len(b) < n: break
        yield np.frombuffer(b, np.uint8).reshape(h, w, 3)
    pr.wait()


def lum_sat(a):
    f = a.astype(np.int32)
    return (299 * f[..., 0] + 587 * f[..., 1] + 114 * f[..., 2]) // 1000, f.max(-1) - f.min(-1)


def epais_objets(C, it, k=1.0):
    """Objets blancs ÉPAIS (bâton de craie, flacon blanc) : ce qui reste après une ouverture.
    Le croisement d'un « t » gras (MYBEET, traits de 8 px) survit aussi à l'ouverture, mais petit (60 px)
    et mince (4,2 px du bord au milieu) : il n'est pas pris, sinon la lettre est grignotée (v10).
    La craie, même à moitié cachée par les doigts, fait au moins 5 px du bord au milieu (FB1464)."""
    ep = ndi.binary_opening(C, iterations=it)
    if not ep.any(): return ep
    lab, n = ndi.label(ep)
    idx = range(1, n + 1)
    aires = np.asarray(ndi.sum(ep, lab, idx))
    demi = np.asarray(ndi.maximum(ndi.distance_transform_edt(C), lab, idx))
    garde = (aires >= 100 * k * k) | (demi >= 4.6 * k)
    return np.isin(lab, 1 + np.nonzero(garde)[0])


def texte(band, k=1.0):
    """Sous-titre = bloc de texte blanc pur (bien plus dense que la craie), centré, 1 ou 2 lignes.
    Rend (cadre x0,y0,x1,y1 ou None, pixels blancs du sous-titre)."""
    lum, sat = lum_sat(band)
    C = (lum > 225) & (sat < 35)
    vide = (None, np.zeros_like(C))
    if C.sum() < 80 * k * k: return vide
    # bâton de craie, flacon blanc : objets blancs épais, pas des lettres (sinon le sous-titre voisin n'est pas reconnu)
    ep = epais_objets(C, max(3, round(5 * k)), k)
    if ep.any():
        lab0, _ = ndi.label(C)
        C = C & ~np.isin(lab0, np.unique(lab0[ep]))
    r = lignes_sous_titre(band, C, k)
    if r is None:
        # dessin à la craie collé au sous-titre (souligné, verre, rayons) : on retire les grands traits peu remplis et on réessaie
        lab0, _ = ndi.label(C)
        ot = []
        for j, sl in enumerate(ndi.find_objects(lab0)):
            h, w = sl[0].stop - sl[0].start, sl[1].stop - sl[1].start
            if (w >= 70 * k or h >= 55 * k) and (lab0[sl] == j + 1).sum() < 0.3 * h * w: ot.append(j + 1)
        if ot:
            C = C & ~np.isin(lab0, ot)
            r = lignes_sous_titre(band, C, k)
    if r is None: return vide
    best = r
    m = np.zeros_like(C); m[best[1]:best[3] + 1, best[0]:best[2] + 1] = True
    return best, C & m


def lignes_sous_titre(band, C, k, avec_rose=True):
    # une ligne à la fois (dilatation en deux passes 1D, rapide), puis les lignes voisines du même sous-titre sont réunies
    g = ndi.maximum_filter1d(ndi.maximum_filter1d(C.view(np.uint8), max(3, int(21 * k)), axis=0), max(3, int(31 * k)), axis=1).astype(bool)
    lab, n = ndi.label(g)
    lignes = []
    for i, sl in enumerate(ndi.find_objects(lab)):
        ys, xs = sl
        h, w = ys.stop - ys.start, xs.stop - xs.start
        cnt = int(C[sl][lab[sl] == i + 1].sum())
        dens = cnt / (h * w)
        cx = (xs.start + xs.stop) / 2
        if h < 22 * k or h > 135 * k or w < 60 * k or not 0.08 <= dens <= 0.35 or abs(cx - band.shape[1] / 2) > 140 * k: continue
        # un sous-titre = plusieurs lettres séparées ; le bâton de craie ou un reflet = 1 ou 2 blocs
        if ndi.label(C[sl] & (lab[sl] == i + 1))[1] < 5: continue
        if ys.start < 20 * k: continue  # collé en haut de la bande : le bouchon du flacon, pas un sous-titre
        if avec_rose and rose(band, (xs.start, ys.start, xs.stop - 1, ys.stop - 1), int(20 * k)) > 0.01: continue  # le flacon, pas du texte
        lignes.append((cnt, [xs.start, ys.start, xs.stop - 1, ys.stop - 1]))
    if not lignes: return None
    lignes.sort(key=lambda c: -c[0])
    best = lignes[0][1]
    for _, c in lignes[1:]:
        ecart = max(c[1] - best[3], best[1] - c[3])
        if c[0] < best[2] and c[2] > best[0] and ecart < 45 * k:
            best = [min(best[0], c[0]), min(best[1], c[1]), max(best[2], c[2]), max(best[3], c[3])]
    return tuple(int(v) for v in best)


def lettres_contour(band, k=1.0):
    """Lettres des sous-titres : blanches, petites, entourées de leur contour noir (la craie et l'étiquette du flacon n'en ont pas)."""
    lum, sat = lum_sat(band)
    C = (lum > 225) & (sat < 35)
    lab, nl = ndi.label(C)
    if not nl: return C
    idx = np.arange(1, nl + 1)
    noir = ndi.maximum_filter((lum < 30).astype(np.uint8), size=max(5, int(9 * k))).astype(bool)
    taille = ndi.sum(C, lab, idx); pres = ndi.sum(noir & C, lab, idx)
    ok = np.zeros(nl + 1, bool)
    for j, sl in zip(idx, ndi.find_objects(lab)):
        h, w = sl[0].stop - sl[0].start, sl[1].stop - sl[1].start
        ok[j] = h <= 60 * k and w <= 90 * k and taille[j - 1] >= 20 * k * k and pres[j - 1] >= 0.6 * taille[j - 1]
    return ok[lab]


def rose(band, bb, marge=0):
    x0, y0, x1, y1 = max(0, bb[0] - marge), max(0, bb[1] - marge), bb[2] + marge, bb[3] + marge
    f = band[y0:y1 + 1, x0:x1 + 1].astype(np.int32)
    r, g, b = f[..., 0], f[..., 1], f[..., 2]
    return float(((r - g > 80) & (b - g > 10) & (r > 90)).mean()) if f.size else 0.0


def bas_rose(band):
    """Dernière ligne (dans la bande) où l'on voit du rose/bordeaux du produit au centre de l'image, ou -1."""
    f = band[:, 150:930].astype(np.int32)
    m = ((f[..., 0] - f[..., 1] > 80) & (f[..., 2] - f[..., 1] > 10) & (f[..., 0] > 90)).sum(1) > 6
    ys = np.nonzero(m)[0]
    return int(ys.max()) if len(ys) else -1


def produit(band, bb):
    """Part de pixels du produit (étiquette rose, gélules bordeaux) autour du sous-titre."""
    x0, y0, x1, y1 = max(0, bb[0] - 40), max(0, bb[1] - 30), bb[2] + 40, bb[3] + 30
    f = band[y0:y1, x0:x1].astype(np.int32)
    r, g, b = f[..., 0], f[..., 1], f[..., 2]
    # rose / bordeaux (b > g) ; la peau de la main a b < g et n'est pas prise
    return float(((r - g > 80) & (b - g > 10) & (r > 90)).mean())


def compatible(a, b):
    return abs(a[0] - b[0]) < 30 and abs(a[2] - b[2]) < 30 and abs(a[1] - b[1]) < 20 and abs(a[3] - b[3]) < 20


# ---------- 1) repérage ----------
print('repérage des sous-titres français…', flush=True)
fr, prod, basr, Cs = [], [], [], []
# dessin à la craie fixe collé au sous-titre (fin de FB1464) : les pixels blancs présents dans 90 % des 3 s
# précédentes sont le dessin ; le sous-titre, lui, vient d'apparaître
hist, somme = deque(), np.zeros((BH, W), np.int16)
for b in images(A.finie, f'crop={W}:{BH}:0:{B0}', W, BH):
    bb = texte(b)[0]
    lum, sat = lum_sat(b); C = (lum > 225) & (sat < 35)
    if bb is None and len(hist) >= round(2 * FPS) and C.sum() > 2000:
        fixe = ndi.binary_dilation(somme >= 0.9 * len(hist), iterations=2)
        bb = lignes_sous_titre(b, C & ~fixe, 1.0)
    if bb is None and C.sum() > 1000:
        bb = lignes_sous_titre(b, lettres_contour(b), 1.0, avec_rose=False)
    hist.append(np.packbits(C)); somme += C; Cs.append(hist[-1])
    if len(hist) > round(3 * FPS): somme -= np.unpackbits(hist.popleft(), count=C.size).reshape(C.shape)
    fr.append(bb); prod.append(produit(b, bb) if bb else 0.0); basr.append(bas_rose(b))
N = len(fr)
pl = [None] * N
if A.origine:
    ow, oh, _ = sonde(A.origine)
    cw, ch, cx, cy = (int(v) for v in (A.origine_crop or f'{ow}:{oh}:0:0').split(':'))
    k = cw / W
    yb0, yb1 = int(B0 * k), int(B1 * k)
    print(f'repérage des anciens sous-titres (échelle {k:.2f})…', flush=True)
    vf = f'crop={cw}:{yb1 - yb0}:{cx}:{cy + yb0}'
    for n, b in enumerate(images(A.origine, vf, cw, yb1 - yb0)):
        if n >= N: break
        bb = texte(b, k)[0]
        if bb: pl[n] = (bb[0] / k, bb[1] / k + 0, bb[2] / k, bb[3] / k)

# segments : suites d'images avec le même sous-titre français (trous de 2 images comblés)
segs = []
for n, b in enumerate(fr):
    if b is None: continue
    if segs and n - segs[-1]['b'] <= 3 and compatible(segs[-1]['ref'], b):
        segs[-1]['b'] = n; segs[-1]['boxes'].append(b)
    else:
        segs.append({'a': n, 'b': n, 'ref': b, 'boxes': [b]})
segs = [s for s in segs if s['b'] - s['a'] >= 3]


# suivi : une phrase repérée reste suivie tant que ses lettres sont encore là (le sous-titre est incrusté par-dessus la main
# et la craie, ses pixels restent blancs), même si le repérage image par image la perd (craie qui dessine à côté)
def blancs(n):
    return np.unpackbits(Cs[n], count=BH * W).reshape(BH, W).astype(bool)


def lettres(n):
    bb = fr[n]; r = np.zeros((BH, W), bool)
    r[max(0, bb[1] - 4):bb[3] + 5, max(0, bb[0] - 4):bb[2] + 5] = True
    return blancs(n) & r


for i, s in enumerate(segs):
    M = lettres(s['a']); tot = M.sum(); n = s['a'] - 1
    while tot and n > (segs[i - 1]['b'] if i else -1) and (blancs(n) & M).sum() >= 0.75 * tot: n -= 1
    s['a'] = n + 1
for i, s in enumerate(segs):
    M = lettres(s['b']); tot = M.sum(); n = s['b'] + 1
    while tot and n < (segs[i + 1]['a'] if i + 1 < len(segs) else N) and (blancs(n) & M).sum() >= 0.75 * tot: n += 1
    s['b'] = n - 1
for i, s in enumerate(segs):
    s['fin_texte'] = s['b']
    nxt = segs[i + 1]['a'] if i + 1 < len(segs) else N
    trou = [n for n in range(s['b'] + 1, nxt) if pl[n] is not None]
    if trou and trou[-1] - s['b'] <= A.prolonge: s['b'] = min(nxt - 1, trou[-1] + 2)
    bx = s['boxes']
    s['texte'] = (min(b[0] for b in bx), min(b[1] for b in bx), max(b[2] for b in bx), max(b[3] for b in bx))
    x0, y0 = min(b[0] for b in bx) - 26, min(b[1] for b in bx) - 16
    x1, y1 = max(b[2] for b in bx) + 26, max(b[3] for b in bx) + 20
    for n in range(s['a'], s['b'] + 1):
        if pl[n] is not None:
            x0, y0 = min(x0, pl[n][0] - 12), min(y0, pl[n][1] - 10)
            x1, y1 = max(x1, pl[n][2] + 12), max(y1, pl[n][3] + 12)
    # les sous-titres sont centrés : une main ou la craie qui cache un bout de la phrase ne doit pas la couper
    t = s['texte']; s['texte'] = (min(t[0], W - 1 - t[2]), t[1], max(t[2], W - 1 - t[0]), t[3])
    x0, x1 = min(x0, W - 1 - x1), max(x1, W - 1 - x0)
    br = max(basr[s['a']:s['b'] + 1])
    s['plancher'] = br + 24 if br >= 0 else 0
    if br >= 0: y0 = max(y0, br + 24)
    s['boite'] = (max(0, int(x0)), max(0, int(y0)), min(W - 1, int(x1)), min(BH - 1, int(y1)))
    s['produit'] = max(prod[s['a']:s['fin_texte'] + 1]) > 0.01 or s['boite'][1] > s['texte'][1] - 4
    if s['produit'] and A.fond_sur_produit:
        # sous-titre posé sur le flacon : fond serré autour des lettres seulement (pas la zone des anciens sous-titres)
        t = s['texte']
        s['boite'] = (max(0, t[0] - 22), max(0, t[1] - 8), min(W - 1, t[2] + 22), min(BH - 1, t[3] + 10))
        s['produit'] = False; s['plancher'] = 0; s['serre'] = True
sans = [s for s in segs if s['produit']]
segs = [s for s in segs if not s['produit']]
# trou entre deux phrases : comblé s'il est très court (0,17 s : 4 images à 24 i/s, 5 à 30 i/s), ou jusqu'à
# --combler secondes si l'ancien sous-titre y était (sa zone effacée apparaissait un instant entre deux fonds, MYBEET v10),
# ou jusqu'à 1,25 s quand le texte blanc reste là pendant tout le trou (v11, FB1464 : « par jour, » sur le flacon)
def comble(s, s2):
    g = range(s['b'] + 1, s2['a'])
    if not g: return False
    if len(g) <= round(0.17 * FPS): return True
    if len(g) <= round(A.combler * FPS) and any(pl[n] is not None for n in g): return True
    if len(g) > round(1.25 * FPS): return False
    # l'ancien sous-titre est là (même moment), ou deux phrases écrites sur le flacon de suite
    if sum(pl[n] is not None for n in g) < 0.8 * len(g) and not (s.get('serre') and s2.get('serre')): return False
    t1, t2 = s['texte'], s2['texte']
    r = np.zeros((BH, W), bool)
    r[min(t1[1], t2[1]):max(t1[3], t2[3]) + 1, min(t1[0], t2[0]):max(t1[2], t2[2]) + 1] = True
    ref = min((blancs(s['b']) & r).sum(), (blancs(s2['a']) & r).sum())
    return ref > 0 and all((blancs(n) & r).sum() >= 0.3 * ref for n in g)


for s, s2 in zip(segs, segs[1:]):
    if comble(s, s2):
        trou = range(s['b'] + 1, s2['a'])
        x0, y0, x1, y1 = s['boite']
        if not s.get('serre'):  # fond serré sur le flacon : il ne s'agrandit pas
            for n in trou:
                if pl[n] is not None:
                    x0, y0 = min(x0, int(pl[n][0] - 12)), min(y0, int(pl[n][1] - 10))
                    x1, y1 = max(x1, int(pl[n][2] + 12)), max(y1, int(pl[n][3] + 12))
            x0, x1 = min(x0, W - 1 - x1), max(x1, W - 1 - x0)
            br = max(basr[s['a']:s2['a']])
            if br >= 0: y0 = max(y0, br + 24)  # jamais sur le produit
        s['boite'] = (max(0, x0), max(0, y0), min(W - 1, x1), min(BH - 1, y1))
        s['b'] = s['fin_texte'] = s2['a'] - 1
        t1, t2 = s['texte'], s2['texte']
        s['texte'] = (min(t1[0], t2[0]), min(t1[1], t2[1]), max(t1[2], t2[2]), max(t1[3], t2[3]))
seg_de = [None] * N
for i, s in enumerate(segs):
    for n in range(s['a'], s['b'] + 1): seg_de[n] = i
pl_seul = sum(1 for n in range(N) if pl[n] is not None and seg_de[n] is None)
print(f'{len(sans)} sous-titres sur le produit laissés sans fond :', [round(s['a'] / FPS, 1) for s in sans], flush=True)
print(f'{N} images, {len(segs)} sous-titres, {sum(1 for n in range(N) if seg_de[n] is not None)} images avec fond ; '
      f'anciens sous-titres sans fond : {pl_seul} images', flush=True)
json.dump({'version': VERSION, 'segments': [{k: s[k] for k in ('a', 'b', 'fin_texte', 'boite')} for s in segs],
           'anciens_sans_fond': [n for n in range(N) if pl[n] is not None and seg_de[n] is None]},
          open(os.path.splitext(A.sortie)[0] + '_zones.json', 'w'))


# ---------- 2) dessin ----------
def masque_boite(bw, bh, rayon=28):
    s = 3
    m = Image.new('L', (bw * s, bh * s), 0)
    ImageDraw.Draw(m).rounded_rectangle([0, 0, bw * s - 1, bh * s - 1], radius=rayon * s, fill=255)
    return np.asarray(m.resize((bw, bh), Image.LANCZOS), np.float32)[..., None] / 255.0


MASQ = {}
etat = {'calque': None, 'seg': None}


def traite(img, n):
    i = seg_de[n]
    if i is None: return img
    s = segs[i]
    if n <= s['fin_texte']:
        # texte vivant : tous les pixels blancs dans le cadre du sous-titre (les 2 lignes), quel que soit le repérage de cette image
        lum, sat = lum_sat(img[B0:B1])
        tx0, ty0, tx1, ty1 = s['texte']
        T = np.zeros(lum.shape, bool)
        T[max(0, ty0 - 4):ty1 + 5, max(0, tx0 - 4):tx1 + 5] = True
        blanc = (lum > 225) & (sat < 35)
        T &= blanc
        # ligne voisine du même sous-titre que le repérage a manquée (dessin à la craie collé) : on reprend les lettres
        # entières au-dessus et au-dessous (petites, et déjà en partie dans le texte ou entourées de leur contour noir)
        E = np.zeros(lum.shape, bool)
        E[max(0, ty0 - 64):ty1 + 65, max(0, tx0 - 4):tx1 + 5] = True
        E &= blanc
        lab, nl = ndi.label(E)
        if nl:
            idx = np.arange(1, nl + 1)
            noir = ndi.maximum_filter((lum < 30).astype(np.uint8), size=9).astype(bool)
            taille = ndi.sum(E, lab, idx); pres = ndi.sum(noir & E, lab, idx); dedans = ndi.sum(T, lab, idx)
            ok = []
            for j, sl in zip(idx, ndi.find_objects(lab)):
                h, w = sl[0].stop - sl[0].start, sl[1].stop - sl[1].start
                if h <= 60 and w <= 90 and (dedans[j - 1] > 0 or (taille[j - 1] >= 20 and pres[j - 1] >= 0.6 * taille[j - 1])):
                    ok.append(j)
            if ok: T |= np.isin(lab, ok)
        # un objet blanc épais (bâton de craie, flacon) n'est pas une lettre : il passe sous le fond comme le reste
        epais = epais_objets(T, 5)
        if epais.any():  # seulement la craie et ses bords : une lettre qui la touche reste entière
            T &= ~ndi.binary_dilation(epais, iterations=4)
        # le fond couvre toujours toutes les lignes du sous-titre (« c'est deux / boîtes achetées, » : 1re ligne retrouvée)
        if T.any():
            ys = np.nonzero(T.any(1))[0]
            x0, y0, x1, y1 = s['boite']
            ny0 = max(s.get('plancher', 0), min(y0, int(ys[0]) - 14))
            ny1 = min(BH - 1, max(y1, int(ys[-1]) + 16))
            if (ny0, ny1) != (y0, y1): s['boite'] = (x0, ny0, x1, ny1)
        zone = ndi.binary_dilation(T, iterations=3)  # petite croix : rapide
        al_plein = np.clip((lum.astype(np.float32) - 70) / 155, 0, 1) * zone
    x0, y0, x1, y1 = s['boite']
    band = img[B0:B1].astype(np.float32)
    reg = band[y0:y1 + 1, x0:x1 + 1]
    if (x1 - x0 + 1, y1 - y0 + 1) not in MASQ: MASQ[(x1 - x0 + 1, y1 - y0 + 1)] = masque_boite(x1 - x0 + 1, y1 - y0 + 1)
    mb = MASQ[(x1 - x0 + 1, y1 - y0 + 1)]
    sombre = reg * (1 - A.opacite) + 12.0 * A.opacite
    if n <= s['fin_texte']:
        etat['calque'] = (al_plein[y0:y1 + 1, x0:x1 + 1, None], reg.copy()); etat['seg'] = i
    if etat['seg'] == i and etat['calque'] is not None and etat['calque'][1].shape == reg.shape:
        al, coul = etat['calque']
    else:
        al, coul = np.zeros(reg.shape[:2] + (1,), np.float32), reg
    nouv = al * coul + (1 - al) * sombre
    out = reg * (1 - mb) + nouv * mb
    img = img.copy()
    img[B0 + y0:B0 + y1 + 1, x0:x1 + 1] = np.clip(out + 0.5, 0, 255).astype(np.uint8)
    return img

if A.apercu:
    voulu = sorted(int(round(float(t) * FPS)) for t in A.apercu.split(','))
    os.makedirs(A.dossier_apercu, exist_ok=True)
    for n, img in enumerate(images(A.finie, 'null', W, H)):
        if n > voulu[-1]: break
        apres = traite(img, n)
        if n in voulu:
            a = Image.fromarray(np.concatenate([img[B0 - 220:B1 + 60], apres[B0 - 220:B1 + 60]], 1))
            a.save(os.path.join(A.dossier_apercu, f'avant_apres_{n / FPS:06.1f}s.png'))
            print('aperçu', round(n / FPS, 2), 's', 'fond' if seg_de[n] is not None else 'sans fond', flush=True)
    sys.exit(0)

enc = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', RATE, '-i', '-',
                        '-i', A.finie, '-map', '0:v', '-map', '1:a?', '-c:v', 'libx264', '-preset', 'medium', '-crf', str(A.crf),
                        '-profile:v', 'high', '-pix_fmt', 'yuv420p', '-c:a', 'copy', '-movflags', '+faststart', A.sortie],
                       stdin=subprocess.PIPE)
for n, img in enumerate(images(A.finie, 'null', W, H)):
    enc.stdin.write(traite(img, n).tobytes())
    if n % 500 == 0: print(f'{n}/{N}', flush=True)
enc.stdin.close(); enc.wait()
print('fini :', A.sortie)
