"""Fond sombre arrondi derrière les sous-titres d'une vidéo DÉJÀ FINIE (sous-titres français incrustés),
pour cacher le flou laissé par l'effacement des anciens sous-titres, sans le dossier de travail.

- Les sous-titres français de la vidéo finie restent tels quels (mêmes mots, même moment) : seuls leurs
  pixels blancs sont gardés ; leur ombre floue et le fond baveux passent sous le fond sombre.
  Un sous-titre est reconnu à son ombre noire décalée en bas à droite (la craie n'en a pas).
- Avec --origine (la pub d'origine, par ex. la moitié gauche d'une vidéo de comparaison, même nombre
  d'images), les anciens sous-titres sont repérés pour que le fond couvre aussi leur zone effacée ;
  un ancien sous-titre qui reste affiché après le français (2 s au plus) garde le fond et le dernier texte.
- Une seule compression (crf 18), le son est copié.
- Karaoké : le mot dit en couleur (rose 216,27,96 ou jaune 255,212,0, --couleurs-mots) reste au-dessus du fond comme le blanc (v12).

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

VERSION = 20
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
p.add_argument('--couleurs-mots', default='216,27,96;255,212,0',
               help="couleurs du mot dit en karaoké (r,g,b;r,g,b) : gardées au-dessus du fond comme le blanc")
p.add_argument('--rose-bg', type=int, default=30,
               help="produit rose/bordeaux = b - g au-dessus de cette valeur (étiquette Betalia 75-90, gélules ~48 ; pulls rouges de Noël < 20)")
p.add_argument('--serre', action='store_true',
               help="fond serré autour des mots français partout (pas toute la zone des anciens sous-titres), v16 FB1464 : "
                    "« les sous-titres prennent beaucoup de place »")
p.add_argument('--larges', default='',
               help="avec --serre : images a-b,c-d où le fond reste large (zone effacée des anciens sous-titres floue à côté des mots, "
                    "voir controle_serre.py)")
p.add_argument('--karaoke', default='',
               help="transcription de la voix avec l'heure de chaque mot (Groq verbose_json, clé 'words') : le mot dit passe en couleur")
p.add_argument('--couleur-karaoke', default='216,27,96', help='couleur du mot dit (rose Betalia par défaut ; jaune : 255,212,0)')
p.add_argument('--couleur-sur-produit', default='255,212,0', help="couleur du mot dit posé sur le produit rose (le rose ne s'y lit pas)")
p.add_argument('--redessine', action='store_true',
               help="avec --karaoke plan.json (mots_par_police.py) : fond sombre plein serré autour des mots, qui cache tout "
                    "(ancien texte, étiquette du flacon, craie), et sous-titre RÉÉCRIT par-dessus, net, contour noir franc, "
                    "mot dit en couleur (v20, FB1464 : lettres de l'étiquette et craie vues à travers le fond, 2 phrases mêlées à 2:43)")
p.add_argument('--opacite-redessin', type=float, default=0.98,
               help="0,95 laissait voir l'ancien texte en gris pâle là où il diffère du nouveau (fondu de FB1464 2:43)")
p.add_argument('--police', default='/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf',
               help='police des sous-titres de la vidéo de base (rendu.sous_titres.police de la fiche)')
p.add_argument('--taille', type=int, default=45, help='taille des sous-titres de la vidéo de base (rendu.sous_titres.taille)')
p.add_argument('--contour', type=int, default=3, help='contour noir des lettres réécrites (px)')
A = p.parse_args()
B0, B1 = (int(v) for v in A.bande.split(','))
W, H = 1080, 1920
BH = B1 - B0
COUL = [tuple(int(v) for v in c.split(',')) for c in A.couleurs_mots.split(';') if c.strip()]
LARGES = [tuple(int(v) for v in r.split('-')) for r in A.larges.split(',') if r.strip()]
KCOUL = np.array([int(v) for v in A.couleur_karaoke.split(',')], np.float32)
KCOUL2 = np.array([int(v) for v in A.couleur_sur_produit.split(',')], np.float32)
VOIX = []; KAR = {}; PRESENT = set()
if A.karaoke:
    _kj = json.load(open(A.karaoke))
    for _a, _b in _kj.get('presents', []): PRESENT.update(range(_a, _b + 1))
    if 'sous_titres' in _kj:  # plan (mots_dans_fond.py / karaoke_fini.py) : image -> boîte du mot dit (pixels de l'image)
        _kf = float(_kj.get('fps', 24))
        for _st in _kj['sous_titres']:
            for _m in _st['mots']:
                for _n in range(int(round(_m['t0'] * _kf)), int(round(_m['t1'] * _kf))):
                    if _st['debut'] <= _n <= _st['fin']: KAR[_n] = tuple(_m['boite'])
    else:  # transcription seule : mots de la voix (heure de début / fin), sans les signes seuls
        for _w in _kj.get('words', []):
            if any(ch.isalnum() for ch in _w.get('word', '')): VOIX.append((float(_w['start']), float(_w['end'])))
KS = {'seg': None, 'T': None, 'mots': [], 'j0': 0}
# --redessine : phrases du plan (texte, boîte de chaque mot écrite avec la police de la vidéo, images où chaque mot est dit)
PH, PH_AT = [], {}
if A.redessine:
    if not KAR: sys.exit('--redessine demande --karaoke plan.json (outils/sous-titres-karaoke/mots_par_police.py)')
    from PIL import ImageFont
    FONTE = ImageFont.truetype(A.police, A.taille)
    for _st in _kj['sous_titres']:
        _ms = [(m['mot'], tuple(m['boite']), int(round(m['t0'] * _kf)), int(round(m['t1'] * _kf))) for m in _st['mots']]
        if not _ms: continue
        _bx = [m[1] for m in _ms]
        PH.append({'debut': _st['debut'], 'fin': _st['fin'], 'mots': _ms, 'texte': _st.get('texte', ''),
                   'cadre': (min(b[0] for b in _bx), min(b[1] for b in _bx) - B0, max(b[2] for b in _bx), max(b[3] for b in _bx) - B0)})
        for _n in range(_st['debut'], _st['fin'] + 1): PH_AT.setdefault(_n, []).append(len(PH) - 1)


def disposition(T):
    """Mots d'un sous-titre (boîtes x0,y0,x1,y1 dans la bande), ligne par ligne, de gauche à droite.
    Lignes : centres des vraies lettres (hauteur >= 18) groupés (écart > 25 px = autre ligne) ; accents et points
    rattachés à la ligne la plus proche. Mots : écart de plus de 9 px entre lettres."""
    lab, k = ndi.label(T)
    if not k: return []
    sl = ndi.find_objects(lab)
    comp = [(q[0].start, q[0].stop - 1, q[1].start, q[1].stop - 1) for q in sl if q is not None]
    coeur = sorted(((c[0] + c[1]) / 2 for c in comp if c[1] - c[0] + 1 >= 18))
    if not coeur: return []
    centres = [[coeur[0]]]
    for c in coeur[1:]:
        if c - centres[-1][-1] > 25: centres.append([c])
        else: centres[-1].append(c)
    cl = [float(np.mean(c)) for c in centres]
    lignes = [[] for _ in cl]
    for c in comp:  # loin de toute ligne (bas du flacon, trait de craie sous le fond) : pas une lettre
        d = [abs((c[0] + c[1]) / 2 - y) for y in cl]
        if min(d) <= 30 and c[1] - c[0] + 1 <= 60: lignes[int(np.argmin(d))].append(c)
    out = []
    for lg in lignes:
        lg.sort(key=lambda c: c[2]); mots = []
        for c in lg:
            if mots and c[2] - mots[-1][2] <= 9:
                m = mots[-1]; mots[-1] = [min(m[0], c[2]), min(m[1], c[0]), max(m[2], c[3]), max(m[3], c[1])]
            else: mots.append([c[2], c[0], c[3], c[1]])
        out += mots
    return out


def karaoke(img, n, i, T, zone, bnd):
    """Le mot dit passe en couleur (v16). Un sous-titre = les mots qu'il montre, pris dans l'ordre dans la voix
    à partir du premier mot encore en cours quand il apparaît."""
    t = n / FPS
    if KS['seg'] != i or KS['T'] is None or (T & KS['T']).sum() < 0.5 * (T | KS['T']).sum():
        mots = disposition(T)
        j0 = next((j for j, (a, e) in enumerate(VOIX) if e > t - 0.1), len(VOIX))
        KS.update(seg=i, T=T.copy(), mots=mots, j0=j0)
        if os.environ.get('FS_DEBUG'): print('karaoké', n, round(t, 2), 'mots', mots, 'voix', VOIX[j0:j0 + len(mots)], flush=True)
    elif T.sum() > 1.05 * KS['T'].sum():  # image plus complète (main ou craie partie) : mots refaits
        mots = disposition(T)
        if len(mots) >= len(KS['mots']): KS.update(T=T.copy(), mots=mots)
    mots, j0 = KS['mots'], KS['j0']
    if not mots: return img
    vs = VOIX[j0:j0 + len(mots)]
    actif = 0
    for j, (a, e) in enumerate(vs):
        if a <= t + 0.02: actif = j
    return colorie(img, mots[min(actif, len(mots) - 1)], zone, bnd)


def colorie(img, mot, zone, bnd):
    """Lettres du mot (boîte x0,y0,x1,y1 dans la bande) passées dans la couleur du karaoké ;
    sur le produit rose (étiquette Betalia sous le mot, image d'origine), dans la couleur sur produit (jaune)."""
    wx0, wy0, wx1, wy1 = mot
    ry0, ry1 = max(0, wy0 - 6), min(BH, wy1 + 7); rx0, rx1 = max(0, wx0 - 4), min(W, wx1 + 5)
    coul = KS['coul']
    o = img[B0 + ry0:B0 + ry1, rx0:rx1].astype(np.float32)
    l = o @ np.array([0.299, 0.587, 0.114], np.float32)
    wgt = np.clip((l - 60) / 170, 0, 1) * zone[ry0:ry1, rx0:rx1]
    # seulement près du contour noir des lettres (image d'origine) : les lettres blanches de l'étiquette du flacon,
    # vues à travers le fond, ne prennent pas la couleur (« EXTRAIT » en jaune, FB1464 2:48, v16)
    # (seulement sur le produit : ailleurs l'ombre décalée à droite laissait le jambage gauche des « l », « t », « c »
    # en blanc, FB1464 v18)
    if coul is KCOUL2:
        lo = bnd[ry0:ry1, rx0:rx1].astype(np.float32) @ np.array([0.299, 0.587, 0.114], np.float32)
        wgt *= ndi.maximum_filter((lo < 45).astype(np.uint8), size=11) > 0
    o -= wgt[..., None] * (255.0 - coul)
    img[B0 + ry0:B0 + ry1, rx0:rx1] = np.clip(o + 0.5, 0, 255).astype(np.uint8)
    return img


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


def ouvre(m, n):
    """Ouverture carrée n x n (rapide, filtres 1D) : ne garde que les zones épaisses (pas les lettres)."""
    u = m.astype(np.uint8)
    e = ndi.minimum_filter1d(ndi.minimum_filter1d(u, n, axis=0), n, axis=1)
    return ndi.maximum_filter1d(ndi.maximum_filter1d(e, n, axis=0), n, axis=1).astype(bool)


def pixels_lettres(band, lum=None, sat=None, strict=True):
    """Pixels des lettres d'un sous-titre : blanc pur, ou mot karaoké en couleur (rose, jaune) FIN et bordé du contour noir
    (un fond rose, une étiquette ou le texte rose d'un bandeau blanc n'en sont pas).
    strict=False : tout le blanc pur compte (ancien style à ombre floue décalée : le haut d'une lettre posée sur la main
    n'a pas de noir autour, FB1464 2:16) ; seul le mot en couleur doit être bordé de noir."""
    if lum is None: lum, sat = lum_sat(band)
    blanc = (lum > 225) & (sat < 35)
    L = blanc.copy()
    if COUL:
        f = band.astype(np.int32)
        col = np.zeros(lum.shape, bool)
        for c in COUL:
            col |= ((f[..., 0] - c[0]) ** 2 + (f[..., 1] - c[1]) ** 2 + (f[..., 2] - c[2]) ** 2) < 50 * 50
        if col.any():
            L |= col & ~ouvre(col, 11)
    # une lettre est bordée de son contour (ou de son ombre) noir ; les flocons blancs d'un pull rouge, la neige
    # sur fond clair ou le texte d'un bandeau n'en ont pas (MB1470, 0:16)
    # (contour franc : anneau de luminosité ~10 ; ancienne ombre floue décalée : noire à moins de 12 px de chaque pixel de lettre)
    noir = (lum < 40).astype(np.uint8)
    noir = ndi.maximum_filter1d(ndi.maximum_filter1d(noir, 25, axis=0), 25, axis=1).astype(bool)
    L &= noir
    # poussières de 1 à 9 pixels (bords d'un flocon, reflets) : pas des lettres, et elles collaient des morceaux au sous-titre
    lab, n = ndi.label(L)
    if n:
        taille = np.bincount(lab.ravel())
        L &= (taille >= 10)[lab]
    return L if strict else (L | blanc)


def alpha_couleur(f):
    """Part de chaque pixel qui est la couleur d'un mot karaoké (bords adoucis compris), 0 ailleurs."""
    al = np.zeros(f.shape[:2], np.float32)
    for c in COUL:
        c = np.array(c, np.float32)
        t = (f @ c) / float(c @ c)
        res = np.sqrt(((f - t[..., None] * c) ** 2).sum(-1))
        al = np.maximum(al, np.clip(t, 0, 1) * (res < 45))
    return al


def texte(band, k=1.0, C=None):
    """Sous-titre = bloc de texte blanc pur (bien plus dense que la craie), centré, 1 ou 2 lignes.
    Rend (cadre x0,y0,x1,y1 ou None, pixels blancs du sous-titre)."""
    if C is None: C = pixels_lettres(band)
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


def lignes_sous_titre(band, C, k, avec_rose=True, min_lettres=5):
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
        if h < 22 * k or h > 135 * k or w < 30 * k or not 0.08 <= dens <= 0.35: continue
        # un sous-titre = plusieurs lettres séparées ; le bâton de craie ou un reflet = 1 ou 2 blocs
        nb = ndi.label(C[sl] & (lab[sl] == i + 1))[1]
        if nb < 2: continue
        if ys.start < 20 * k: continue  # collé en haut de la bande : le bouchon du flacon, pas un sous-titre
        if avec_rose and rose(band, (xs.start, ys.start, xs.stop - 1, ys.stop - 1), int(20 * k)) > 0.01: continue  # le flacon, pas du texte
        centre = abs(cx - band.shape[1] / 2) <= 140 * k
        # le morceau principal : au moins 5 lettres, centré ; les autres (« un », « de », mot karaoké écarté) lui sont réunis
        # Un mot karaoké seul à l'écran (« ans. », MB1470 1:28) : 2 lettres suffisent s'il est en couleur (la craie est blanche, v14)
        princ = nb >= min_lettres and w >= 60 * k
        if not princ and COUL and nb >= 2:
            px = band[sl][C[sl] & (lab[sl] == i + 1)].astype(np.int32)
            proche = np.zeros(len(px), bool)
            for c in COUL: proche |= ((px - np.array(c)) ** 2).sum(-1) < 50 * 50
            princ = proche.mean() > 0.5
        lignes.append((cnt, [xs.start, ys.start, xs.stop - 1, ys.stop - 1], princ and centre, centre))
    princ = [c for c in lignes if c[2]]
    if not princ: return None
    princ.sort(key=lambda c: -c[0])
    best = list(princ[0][1])
    reste = sorted((c for c in lignes if c[1] is not princ[0][1]), key=lambda c: -c[0])
    change = True
    while change:
        change = False
        for c in list(reste):
            b = c[1]
            vov = min(b[3], best[3]) - max(b[1], best[1])
            hgap = max(b[0] - best[2], best[0] - b[2])
            ecart = max(b[1] - best[3], best[1] - b[3])
            meme_ligne = vov >= 0.5 * min(b[3] - b[1], best[3] - best[1]) and hgap < 70 * k
            autre_ligne = c[3] and b[0] < best[2] and b[2] > best[0] and ecart < 45 * k
            if meme_ligne or autre_ligne:
                best = [min(best[0], b[0]), min(best[1], b[1]), max(best[2], b[2]), max(best[3], b[3])]
                reste.remove(c); change = True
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


def rose_epais(f):
    """Produit rose/bordeaux (étiquette, gélules, fond des photos) : b nettement > g (la peau de la main et les pulls
    rouges de Noël ont b <= g + 20) et ZONE ÉPAISSE (un mot karaoké rose n'est pas le produit)."""
    if not f.size: return np.zeros(f.shape[:2], bool)
    r, g, b = f[..., 0], f[..., 1], f[..., 2]
    m = (r - g > 80) & (b - g > A.rose_bg) & (r > 90)
    return ouvre(m, 11) if m.any() else m


def rose(band, bb, marge=0):
    x0, y0, x1, y1 = max(0, bb[0] - marge), max(0, bb[1] - marge), bb[2] + marge, bb[3] + marge
    f = band[y0:y1 + 1, x0:x1 + 1].astype(np.int32)
    return float(rose_epais(f).mean()) if f.size else 0.0


def colonnes(bb, marge=60):
    """Colonnes du fond d'un sous-titre (rendu symétrique autour du milieu), + marge."""
    return max(0, min(bb[0], W - 1 - bb[2]) - marge), min(W, max(bb[2], W - 1 - bb[0]) + marge + 1)


def bas_bandeau(band, bb):
    """Bas d'un bandeau blanc (offre, garantie : grand rectangle blanc plein, entier dans la bande) posé au-dessus
    du sous-titre, ou -1. Le fond reste dessous au lieu de mordre sur le bandeau (MB1470, 2:44)."""
    lo, hi = colonnes(bb, 0)
    lum, sat = lum_sat(band[:, lo:hi])
    m = (lum > 225) & (sat < 35)
    if m.sum() < 5000: return -1
    lab, _ = ndi.label(ouvre(m, 11))
    bas = -1
    for sl in ndi.find_objects(lab):
        h, w = sl[0].stop - sl[0].start, sl[1].stop - sl[1].start
        if w >= 250 and 25 <= h <= 140 and sl[0].start > 0 and sl[0].stop - 1 < bb[1] + 10:
            bas = max(bas, sl[0].stop - 1)
    return bas


def bas_rose(band, bb):
    """Dernière ligne (dans la bande) où l'on voit le produit rose/bordeaux AU-DESSUS DU SOUS-TITRE (colonnes du fond,
    rendues symétriques, + 60 px), ou -1. Un pot posé sur le côté de l'image ne compte pas."""
    lo, hi = colonnes(bb)
    m = rose_epais(band[:, lo:hi].astype(np.int32)).sum(1) > 6
    ys = np.nonzero(m)[0]
    return int(ys.max()) if len(ys) else -1


def produit(band, bb):
    """Part de pixels du produit (étiquette rose, gélules bordeaux) sur et autour du sous-titre."""
    x0, y0, x1, y1 = max(0, bb[0] - 40), max(0, bb[1] - 10), bb[2] + 40, bb[3] + 30
    return float(rose_epais(band[y0:y1, x0:x1].astype(np.int32)).mean())


def compatible(a, b):
    return abs(a[0] - b[0]) < 30 and abs(a[2] - b[2]) < 30 and abs(a[1] - b[1]) < 20 and abs(a[3] - b[3]) < 20


# ---------- 1) repérage ----------
print('repérage des sous-titres français…', flush=True)
fr, prod, basr, basb, Cs = [], [], [], [], []
CN = []  # lettres blanches bordées de noir (le sous-titre ; la craie n'a pas de contour), pour le fond serré
blancs_tot = blancs_sans_noir = 0
# dessin à la craie fixe collé au sous-titre (fin de FB1464) : les pixels blancs présents dans 90 % des 3 s
# précédentes sont le dessin ; le sous-titre, lui, vient d'apparaître
hist, somme = deque(), np.zeros((BH, W), np.int16)
for b in images(A.finie, f'crop={W}:{BH}:0:{B0}', W, BH):
    C = pixels_lettres(b)
    bb = texte(b, C=C)[0]
    if bb is None and len(hist) >= round(2 * FPS) and C.sum() > 2000:
        fixe = ndi.binary_dilation(somme >= 0.9 * len(hist), iterations=2)
        bb = lignes_sous_titre(b, C & ~fixe, 1.0)
    if bb is None and C.sum() > 300:
        # phrases courtes (« Non. », « Oui. » : 4 signes) : à 3 lettres si elles ont leur contour noir (la craie n'en a pas, v13)
        # (v15) avec les mots karaoké en couleur : « Betalia. », « C. » seuls en jaune sur la photo rose (MB1470 3:48, 3:55)
        bb = lignes_sous_titre(b, lettres_contour(b) | (C & (lum_sat(b)[1] >= 35)), 1.0, avec_rose=False,
                               min_lettres=3 if C.sum() < 2500 else 5)
    hist.append(np.packbits(C)); somme += C; Cs.append(hist[-1])
    if A.serre or A.redessine:
        l_, s_ = lum_sat(b)
        CN.append(np.packbits((l_ > 200) & (s_ < 45) & (ndi.maximum_filter((l_ < 45).astype(np.uint8), size=11) > 0)))
    if len(hist) > round(3 * FPS): somme -= np.unpackbits(hist.popleft(), count=C.size).reshape(C.shape)
    if bb:  # style des lettres : contour noir franc (karaoké récent) ou ancienne ombre floue
        cr = b[bb[1]:bb[3] + 1, bb[0]:bb[2] + 1]
        l_, s_ = lum_sat(cr); w_ = (l_ > 225) & (s_ < 35)
        blancs_tot += int(w_.sum()); blancs_sans_noir += int((w_ & ~pixels_lettres(cr, l_, s_)).sum())
    fr.append(bb); prod.append(produit(b, bb) if bb else 0.0)
    basr.append(bas_rose(b, bb) if bb else -1); basb.append(bas_bandeau(b, bb) if bb else -1)


N = len(fr)
STRICT = blancs_tot == 0 or blancs_sans_noir / blancs_tot < 0.005
print(f"lettres : {'contour noir franc' if STRICT else 'ombre floue (ancien style)'} "
      f"({100 * blancs_sans_noir / max(1, blancs_tot):.2f} % du blanc sans noir autour)", flush=True)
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


# deux morceaux de la même phrase (ou deux phrases de même taille) à 4 images au plus : un seul fond, qui ne saute pas
def union(bx):
    return (min(b[0] for b in bx), min(b[1] for b in bx), max(b[2] for b in bx), max(b[3] for b in bx))


def recouvre(a, b):
    ix = max(0, min(a[2], b[2]) - max(a[0], b[0]) + 1); iy = max(0, min(a[3], b[3]) - max(a[1], b[1]) + 1)
    aire = lambda r: (r[2] - r[0] + 1) * (r[3] - r[1] + 1)
    return ix * iy / float(aire(a) + aire(b) - ix * iy)


fus = []
for s in segs:
    if fus and s['a'] - fus[-1]['b'] - 1 <= 4 and recouvre(union(fus[-1]['boxes']), union(s['boxes'])) > 0.85:
        fus[-1]['b'] = max(fus[-1]['b'], s['b']); fus[-1]['boxes'] += s['boxes']
    else:
        fus.append(s)
segs = fus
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
    if br >= 0: y0 = max(y0, br + 12)
    # le fond ne peut plus couvrir le haut des lettres sans toucher le produit : sous-titre laissé sans fond
    s['produit'] = max(prod[s['a']:s['fin_texte'] + 1]) > 0.01 or y0 > s['texte'][1] + 2
    bw = max(basb[s['a']:s['b'] + 1])
    if bw >= 0: y0 = max(y0, bw + 4)  # bandeau blanc juste au-dessus : le fond commence sous lui
    # le fond ne monte jamais au-dessus : ni sur le produit, ni sur un bandeau blanc (même quand il s'agrandit au rendu)
    s['plancher'] = max(br + 12 if br >= 0 else 0, bw + 4 if bw >= 0 else 0)
    s['boite'] = (max(0, int(x0)), max(0, int(y0)), min(W - 1, int(x1)), min(BH - 1, int(y1)))
    s['boite_large'] = s['boite']
    if A.serre and not s['produit'] and not any(a <= s['b'] and s['a'] <= b for a, b in LARGES):
        # fond serré : la boîte colle aux mots (mêmes marges qu'avant, sans la zone des anciens sous-titres)
        t = s['texte']
        s['boite'] = (max(0, t[0] - 26), max(0, s['plancher'], t[1] - 16), min(W - 1, t[2] + 26), min(BH - 1, t[3] + 20))
        s['serre'] = True
    if s['produit'] and A.fond_sur_produit:
        # sous-titre posé sur le flacon : fond serré autour des lettres seulement (pas la zone des anciens sous-titres)
        t = s['texte']
        # mais jamais sur un bandeau blanc posé au-dessus (v14, MB1470 2:45 : le fond mordait le bas de « 2 ACHETÉES… »)
        haut = max(0, t[1] - 8, bw + 4 if bw >= 0 else 0)
        s['boite'] = (max(0, t[0] - 22), haut, min(W - 1, t[2] + 22), min(BH - 1, t[3] + 10))
        s['produit'] = False; s['plancher'] = bw + 4 if bw >= 0 else 0; s['serre'] = True; s['sur_flacon'] = True
sans = [s for s in segs if s['produit']]
segs = [s for s in segs if not s['produit']]
# trou entre deux phrases : comblé s'il est très court (0,17 s : 4 images à 24 i/s, 5 à 30 i/s), ou jusqu'à
# --combler secondes si l'ancien sous-titre y était (sa zone effacée apparaissait un instant entre deux fonds, MYBEET v10),
# ou jusqu'à 1,25 s quand le texte blanc reste là pendant tout le trou (v11, FB1464 : « par jour, » sur le flacon)
def comble(s, s2):
    g = range(s['b'] + 1, s2['a'])
    if not g: return False
    # fond serré : il ne cache pas l'ancienne zone, un trou sans texte reste sans fond (fond vide 1-2 images, FB1464 v18)
    serres = s.get('serre') and s2.get('serre')
    if not serres and len(g) <= round(0.17 * FPS): return True
    if not serres and len(g) <= round(A.combler * FPS) and any(pl[n] is not None for n in g): return True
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
            br = max(basr[s['a']:s2['a']]); bw = max(basb[s['a']:s2['a']])
            if br >= 0: y0 = max(y0, br + 12)  # jamais sur le produit
            if bw >= 0: y0 = max(y0, bw + 4)  # ni sur un bandeau blanc
            # produit plus bas pendant le trou : fond de hauteur négative (arrêt MYBEET 3:44, v13) → fond de la phrase gardé
            if y1 - y0 < 30: x0, y0, x1, y1 = s['boite']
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
json.dump({'version': VERSION, 'fps': FPS, 'contour_franc': STRICT,
           'segments': [{k: s[k] for k in ('a', 'b', 'fin_texte', 'boite', 'boite_large', 'texte', 'serre') if k in s} for s in segs],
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


def vide(s, n):
    """aucune lettre bordée de noir dans le cadre du sous-titre (trou entre deux phrases ; la craie seule ne compte pas)"""
    if 'vide' not in s: s['vide'] = {}
    if n not in s['vide']:
        x0, y0, x1, y1 = s['texte']
        m = np.unpackbits(CN[n], count=BH * W).reshape(BH, W)[max(0, y0 - 4):y1 + 5, max(0, x0 - 4):x1 + 5]
        s['vide'][n] = int(m.sum()) < 100
    return s['vide'][n]


def bord_vide(s, n):
    """début ou fin d'une phrase à fond serré sans aucune lettre (8 images au plus) : pas de fond vide.
    (v18 se fiait au plan karaoké, qui ne voit pas les mots courts : « ça, », « pas, » restaient sans fond, v19)"""
    if not (CN and s.get('serre')): return False
    if n - s['a'] < 8 and all(vide(s, m) for m in range(s['a'], n + 1)): return True
    return s['b'] - n < 8 and all(vide(s, m) for m in range(n, s['b'] + 1))


def phrases_de(n, s):
    """--redessine : phrase du plan à réécrire à l'image n, et phrases que le fond doit couvrir.
    Entre deux phrases (fondu enchaîné : les deux textes mêlés, FB1464 2:43), la plus proche, fond sur les deux."""
    if n in PH_AT: return PH_AT[n][-1], PH_AT[n]
    # hors d'un sous-titre repéré : phrase du plan à 3 images au plus (« pas, » 0:32, « La cuisson, » 2:28 : 2-3 images sans fond)
    a, b = (s['a'] - 6, s['b'] + 6) if s is not None else (n - 3, n + 3)
    av = [k for k, q in enumerate(PH) if a <= q['fin'] < n]
    ap = [k for k, q in enumerate(PH) if n < q['debut'] <= b]
    kv = max(av, key=lambda k: PH[k]['fin']) if av else None
    kp = min(ap, key=lambda k: PH[k]['debut']) if ap else None
    if kv is None and kp is None: return None
    k = kv if kp is None or (kv is not None and n - PH[kv]['fin'] <= PH[kp]['debut'] - n) else kp
    proches = [q for q in (kv, kp) if q is not None and (n - PH[q]['fin'] <= 6 if q == kv else PH[q]['debut'] - n <= 6)]
    return k, proches or [k]


MASQ_PH = {}


def juge(couvre, n, s, couvert):
    """--redessine : que montre l'image n ? (lettres blanches bordées de noir de la vidéo de base)
    'rien' : aucune lettre (fin de phrase, trou) : pas de fond (FB1464 v22 : une phrase restait 1 image de trop à 7 endroits) ;
    'autre' : un texte qui n'est pas une phrase voisine du plan : style d'avant (« pas, » et « ça, » remplacés par la voisine) ;
    sinon la phrase du plan dont on voit le plus de lettres (1:25 : « elle garde tous ses nitrates. » déjà là, pas la précédente)."""
    x0 = min(PH[q]['cadre'][0] for q in couvre) - 6; y0 = min(PH[q]['cadre'][1] for q in couvre) - 6
    x1 = max(PH[q]['cadre'][2] for q in couvre) + 6; y1 = max(PH[q]['cadre'][3] for q in couvre) + 6
    if s is not None:
        t = s['texte']; x0, y0, x1, y1 = min(x0, t[0] - 4), min(y0, t[1] - 4), max(x1, t[2] + 4), max(y1, t[3] + 4)
    x0, y0, x1, y1 = max(0, x0), max(0, y0), min(W - 1, x1), min(BH - 1, y1)
    C = np.unpackbits(CN[n], count=BH * W).reshape(BH, W)[y0:y1 + 1, x0:x1 + 1].astype(bool)
    Cd = ndi.binary_dilation(C, iterations=2)
    M = np.zeros(C.shape, bool); rap = {}
    for q in couvre:
        if q not in MASQ_PH:
            im = Image.new('L', (W, BH)); d = ImageDraw.Draw(im)
            for mot, bx, _, _ in PH[q]['mots']:
                l, t, _, _ = FONTE.getbbox(mot, anchor='lm')
                d.text((bx[0] - l, bx[1] - B0 - t), mot, font=FONTE, fill=255, anchor='lm')
            m_ = np.asarray(im) > 100
            MASQ_PH[q] = (m_, ndi.binary_dilation(m_, iterations=4), max(1, int(m_.sum())))
        m_, md, tot = MASQ_PH[q]
        M |= md[y0:y1 + 1, x0:x1 + 1]
        rap[q] = (m_[y0:y1 + 1, x0:x1 + 1] & Cd).sum() / tot
    best = max(couvre, key=lambda q: rap[q])
    if C.sum() < 100 and rap[best] < 0.15: return 'rien'
    if couvert: return PH_AT[n][-1], couvre
    # les lettres vues sont dans les phrases voisines (précision) ET la phrase est bien à l'image (rappel) : « pas, » tombe
    # sous « que tu » de « quoi que tu fasses. » (précision 0,78) mais n'en montre que 8 à 13 % ; fondu de 2:43 : 63 à 71 %
    if C.sum() < 100 or ((C & M).sum() >= 0.6 * C.sum() and rap[best] >= 0.3):
        # fond sur les phrases vraiment à l'image (les deux pendant un fondu ; « pas, » seul, pas sa voisine plus large)
        return best, [q for q in couvre if rap[q] >= 0.3] or [best]
    return 'autre'


CALQ = {}


def calque(k, actif):
    """sous-titre k réécrit (RGBA, dans son cadre + 8 px) : blanc, contour noir franc, mot dit en couleur.
    Chaque mot à la place qu'il a dans la vidéo de base (boîte du plan = la même police, même mise en page)."""
    if (k, actif) not in CALQ:
        x0, y0, x1, y1 = PH[k]['cadre']; m = 8
        im = Image.new('RGBA', (x1 - x0 + 1 + 2 * m, y1 - y0 + 1 + 2 * m), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
        pos = []
        for mot, bx, f0, f1 in PH[k]['mots']:
            l, t, _, _ = FONTE.getbbox(mot, anchor='lm')
            pos.append([bx[0] - l, bx[1] - B0 - t])
        # même ligne : même hauteur (les arrondis des boîtes ne font pas sauter un mot d'un pixel)
        for p_ in pos:
            meme = [q[1] for q in pos if abs(q[1] - p_[1]) < 12]
            p_.append(float(np.median(meme)))
        for j, ((mot, bx, f0, f1), (x, _, y)) in enumerate(zip(PH[k]['mots'], pos)):
            coul = tuple(int(v) for v in KCOUL) if j == actif else (255, 255, 255)
            d.text((round(x) - x0 + m, round(y) - y0 + m), mot, font=FONTE, fill=coul + (255,), anchor='lm',
                   stroke_width=A.contour, stroke_fill=(0, 0, 0, 255))
        a = np.asarray(im, np.float32)
        CALQ[(k, actif)] = (a[..., :3], a[..., 3:] / 255.0)
    return CALQ[(k, actif)]


def redessine(img, n):
    """v20 : fond plein serré autour des mots + sous-titre réécrit. None : pas de phrase du plan ici (style d'avant)."""
    i = seg_de[n]
    s = segs[i] if i is not None else None
    if n not in PH_AT and s is not None and (n > s['fin_texte'] or bord_vide(s, n)): return img
    r = phrases_de(n, s)
    if r is None: return None
    k, couvre = r
    j = juge(couvre, n, s, n in PH_AT)
    if j == 'rien': return img
    if j == 'autre': return None
    k, couvre = j
    x0 = min(PH[q]['cadre'][0] for q in couvre) - 26; y0 = min(PH[q]['cadre'][1] for q in couvre) - 16
    x1 = max(PH[q]['cadre'][2] for q in couvre) + 26; y1 = max(PH[q]['cadre'][3] for q in couvre) + 20
    x0, y0, x1, y1 = max(0, x0), max(0, y0), min(W - 1, x1), min(BH - 1, y1)
    band = img[B0:B1].astype(np.float32)
    reg = band[y0:y1 + 1, x0:x1 + 1]
    if (x1 - x0 + 1, y1 - y0 + 1) not in MASQ: MASQ[(x1 - x0 + 1, y1 - y0 + 1)] = masque_boite(x1 - x0 + 1, y1 - y0 + 1)
    mb = MASQ[(x1 - x0 + 1, y1 - y0 + 1)]
    out = reg * (1 - mb * A.opacite_redessin) + 12.0 * mb * A.opacite_redessin
    q = PH[k]
    # entre deux morceaux de phrase (1 à 6 images), le mot garde sa couleur : celle de l'image la plus proche de la phrase
    # (« confiance, » rose / blanc / rose à 2:43, FB1464, déjà dans la v21)
    m_ = min(max(n, q['debut']), q['fin'])
    actif = next((j for j, (_, _, f0, f1) in enumerate(q['mots']) if f0 <= m_ < f1), None)
    rgb, al = calque(k, actif)
    cx0, cy0 = q['cadre'][0] - 8, q['cadre'][1] - 8
    # calque posé dans la boîte (coupé au bord de l'image si besoin)
    ax0, ay0 = max(cx0, x0), max(cy0, y0)
    ax1, ay1 = min(cx0 + rgb.shape[1], x1 + 1), min(cy0 + rgb.shape[0], y1 + 1)
    if ax1 > ax0 and ay1 > ay0:
        o = out[ay0 - y0:ay1 - y0, ax0 - x0:ax1 - x0]
        a_ = al[ay0 - cy0:ay1 - cy0, ax0 - cx0:ax1 - cx0]
        out[ay0 - y0:ay1 - y0, ax0 - x0:ax1 - x0] = rgb[ay0 - cy0:ay1 - cy0, ax0 - cx0:ax1 - cx0] * a_ + o * (1 - a_)
    img = img.copy()
    img[B0 + y0:B0 + y1 + 1, x0:x1 + 1] = np.clip(out + 0.5, 0, 255).astype(np.uint8)
    return img


def traite(img, n):
    if A.redessine:
        r = redessine(img, n)
        if r is not None: return r
    i = seg_de[n]
    if i is None: return img
    s = segs[i]
    if bord_vide(s, n): return img
    if n <= s['fin_texte']:
        # texte vivant : tous les pixels blancs dans le cadre du sous-titre (les 2 lignes), quel que soit le repérage de cette image
        bnd = img[B0:B1]
        lum, sat = lum_sat(bnd)
        tx0, ty0, tx1, ty1 = s['texte']
        bx0, by0, bx1, by1 = s['boite']
        T = np.zeros(lum.shape, bool)
        T[max(0, ty0 - 4):ty1 + 5, max(0, tx0 - 4):tx1 + 5] = True
        # lettres (blanc pur, et mot karaoké en couleur) dans le fond, et jusqu'à 64 px au-dessus et au-dessous
        cy0, cy1 = max(0, min(ty0 - 64, by0) - 12), min(BH, max(ty1 + 65, by1) + 13)
        cx0, cx1 = max(0, min(tx0, bx0) - 12), min(W, max(tx1, bx1) + 13)
        blanc = np.zeros(lum.shape, bool)
        blanc[cy0:cy1, cx0:cx1] = pixels_lettres(bnd[cy0:cy1, cx0:cx1], lum[cy0:cy1, cx0:cx1], sat[cy0:cy1, cx0:cx1], STRICT)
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
        al_plein = np.clip((lum.astype(np.float32) - 70) / 155, 0, 1)
        if COUL:  # le mot dit en couleur (rose, jaune) reste entier au-dessus du fond
            # seulement autour des lettres EN COULEUR : un fond rose vu entre une lettre blanche et son contour noir
            # passait pour le bord d'un mot rose (taches roses sur « complément », MB1470 2:45, v14)
            # (cœur de la lettre : à moins de 40 de la couleur ; ce fond-là en est à 45-55).
            # Chaque couleur seulement autour de ses lettres : un mot jaune sur la photo rose gardait un liseré rose (v15, 3:48)
            f = bnd[cy0:cy1, cx0:cx1].astype(np.float32)
            for c in COUL:
                cf = np.array(c, np.float32)
                zc = ndi.binary_dilation(T[cy0:cy1, cx0:cx1] & (((f - cf) ** 2).sum(-1) < 40 * 40), iterations=3)
                if not zc.any(): continue
                t = (f @ cf) / float(cf @ cf)
                a = np.clip(t, 0, 1) * (np.sqrt(((f - t[..., None] * cf) ** 2).sum(-1)) < 45)
                al_plein[cy0:cy1, cx0:cx1] = np.maximum(al_plein[cy0:cy1, cx0:cx1], a * zc)
        al_plein = al_plein * zone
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
    if n <= s['fin_texte'] and T.any():
        if KS.get('coul_seg') != i:  # une seule couleur par phrase : jaune si une partie est posée sur le produit rose
            tx0, ty0, tx1, ty1 = s['texte']
            f = bnd[max(0, ty0 - 10):ty1 + 11, max(0, tx0 - 10):tx1 + 11].astype(np.int32)
            rose_ = (f[..., 0] - f[..., 1] > 80) & (f[..., 2] - f[..., 1] > 10) & (f[..., 0] > 90)
            KS.update(coul_seg=i, coul=KCOUL2 if rose_.mean() > 0.04 else KCOUL)
        if KAR and n in KAR:  # plan : boîte du mot fixée pour toute la phrase (la main qui passe ne la déplace pas)
            wx0, wy0, wx1, wy1 = KAR[n]
            img = colorie(img, (wx0, wy0 - B0, wx1, wy1 - B0), zone, bnd)
        elif VOIX:
            img = karaoke(img, n, i, T, zone, bnd)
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
