"""Remplace TOUTE l'étiquette d'un pot vu de face (immobile dans chaque plan, ou qui entre en glissant) par une étiquette propre,
dans une vidéo FINIE (sous-titres déjà incrustés). Cas FB1464 (tableau noir, 01/12/2026) : l'ancienne étiquette collée glissait
(texte coupé à droite) et son bas restait celui du concurrent (texte polonais, drapeau) ; fondus entre plans avec l'ancien pot en transparence.
La main, la craie et les sous-titres restent devant ; les sous-titres qui passent sur le pot sont redessinés (même police, même ombre).
Usage :
  python3 reetiqueter_pot.py entree.mp4 sortie.mp4 plans.json etiquette_enroulee.png [--ratio 1.405] [--apercu dossier]
plans.json : {"plans": [{"images":[a,b]} (pot et caméra immobiles), {"images":[a,b], "mode":"glisse", "gauche_droite":[L,R]} (pot qui entre)],
              "fondus": [{"images":[a,b], "de":<n° du plan avant>, "vers":<n° du plan après>}],
              "sous_titres": {"reglages": <fiche.json : rendu.sous_titres>, "textes": [{"images":[a,b], "texte":"..."}]}}
Étiquette : outils/photos-produit/fabriquer_etiquette.py (dessiner puis enrouler), à la hauteur / largeur du pot vu de face (--ratio).
--apercu : n'écrit que début / milieu / fin de chaque plan (avant | après) dans le dossier, sans vidéo."""
import sys, os, json, argparse, subprocess, numpy as np, cv2

p = argparse.ArgumentParser(); p.add_argument('video'); p.add_argument('sortie'); p.add_argument('plans'); p.add_argument('etiquette')
p.add_argument('--ratio', type=float, default=1.405, help='hauteur / largeur de l étiquette vue de face')
p.add_argument('--bande-st', default='1300,1420', help='lignes y des sous-titres incrustés')
p.add_argument('--apercu', default=None)
p.add_argument('--maxrate', default='3400k', help='débit vidéo maximal (fichier sous 100 Mo pour GitHub)')
p.add_argument('--segment', action='store_true', help='écrit seulement les images des plans, sans perte (à recoller dans la vidéo)')
p.add_argument('--images', default='', help='avec --apercu : liste d images à montrer (sinon début / milieu / fin)')
p.add_argument('--rendu', default='/home/user/amine-monteur-video-ia/amine/scripts', help='dossier de rendu.py (pour redessiner les sous-titres)')
A = p.parse_args()
ST0, ST1 = map(int, A.bande_st.split(','))
ETQ = cv2.imread(A.etiquette).astype(np.float32)
CF = json.load(open(A.plans)); PL = CF['plans']
cap = cv2.VideoCapture(A.video); NB = int(cap.get(cv2.CAP_PROP_FRAME_COUNT)); FPS = cap.get(cv2.CAP_PROP_FPS)
W, H = int(cap.get(3)), int(cap.get(4))


def lire(k):
    cap.set(cv2.CAP_PROP_POS_FRAMES, k); ok, f = cap.read(); return f if ok else None


def rose(f):
    h = cv2.cvtColor(f, cv2.COLOR_BGR2HSV).astype(np.int16); vmin = OPT.get('rose_v_min', 100) if 'OPT' in globals() else 100
    return ((h[..., 0] > 155) | (h[..., 0] < 6)) & (h[..., 1] > 110) & (h[..., 2] > vmin)


def mesure(f, zone=None):
    """haut, gauche, droite de l'étiquette rose (plus grande tache rose, dans la zone si donnée), bords pris au-dessus des sous-titres."""
    if zone:
        x0, y0, x1, y1 = zone; r = mesure_brut(f[y0:y1, x0:x1], 600)
        return None if r is None else (r[0] + y0, r[1] + x0, r[2] + x0)
    return mesure_brut(f, 6000)


def mesure_brut(f, aire_min):
    m = cv2.morphologyEx(rose(f).astype(np.uint8), cv2.MORPH_OPEN, np.ones((3 if aire_min < 6000 else 5,) * 2, np.uint8))
    n, lb, st, _ = cv2.connectedComponentsWithStats(m)
    if n < 2: return None
    j = 1 + st[1:, 4].argmax(); x, y, w, h, a = st[j]
    if a < aire_min: return None
    rows = [r for r in range(y + 4, min(y + max(12, int(0.35 * h)), f.shape[0])) if not (ST0 - 5 <= r <= ST1 + 5)]
    L, R = [], []
    for r in rows:
        xs = np.where(lb[r] == j)[0]
        if len(xs) > 0.6 * w: L.append(xs.min()); R.append(xs.max())
    if len(L) < 4: return None
    return float(y), float(np.median(L)), float(np.median(R) + 1)


# ------------------------------------------------------------------ sous-titres redessinés (police et ombre de rendu.py)
ST = CF.get('sous_titres'); CALQUES = {}
if ST:
    sys.path.insert(0, A.rendu); import rendu
    s = ST['reglages']
    for t in ST['textes']:
        c = rendu.texte_ombre(W, H, t['texte'].split('\n'), s.get('y', int(H * 0.8)), s.get('taille', 36), s.get('graisse', 700), tuple(s.get('couleur', [255, 255, 255])),
                              tuple(s.get('couleur_ombre', [0, 0, 0])), tuple(s.get('decalage', [1, 2])), s.get('flou', 2.0), s.get('trait', 3),
                              interligne=s.get('interligne', 1.28), largeur=s.get('largeur', 600), police_nom=s.get('police'))
        CALQUES[tuple(t['images'])] = c


def calque_de(k):
    for (a, b), c in CALQUES.items():
        if a <= k <= b: return c
    return None


def sous_titres_masque(f, x0, x1, ya, yb):
    """lettres incrustées (blanches, ombre sombre) : à garder devant quand on ne les redessine pas."""
    m = np.zeros((yb - ya, x1 - x0), np.float32); a, b = max(ST0, ya), min(ST1, yb)
    if a >= b: return m
    z = f[a:b, x0:x1]; sombre = (z.max(2) < 70).astype(np.uint8); blanc = (z.min(2) > 200).astype(np.uint8)
    lettres = np.clip(sombre + blanc * cv2.dilate(sombre, np.ones((7, 7), np.uint8)), 0, 1)
    m[a - ya:b - ya] = cv2.dilate(lettres, np.ones((3, 3), np.uint8)); return m


OPT = {}


def teinte_bouchon(etq, f, top, L, R):
    """blanc du bouchon / épaule du pot (au-dessus de l'étiquette) : balance des blancs de la scène, rose Betalia gardé."""
    w = R - L; y0, y1 = int(top - 0.30 * w), int(top - 0.08 * w); x0, x1 = int(L + 0.25 * w), int(R - 0.25 * w)
    z = f[max(0, y0):y1, x0:x1].reshape(-1, 3).astype(np.float32)
    if len(z) < 20: return etq
    blanc = np.percentile(z, 80, axis=0); g = blanc / 250.0
    return np.clip(etq * g[None, None, :], 0, 255)


def teinte(etq, f, x0, y0, x1, y1):
    """couleurs calées sur la scène (rose et blanc de l'étiquette d'origine) et ombre du cylindre (luminosité du rose par colonne)."""
    z = f[y0:y1, x0:x1].astype(np.float32); r = rose(f[y0:y1, x0:x1]); hh = cv2.cvtColor(f[y0:y1, x0:x1], cv2.COLOR_BGR2HSV)
    bl = (hh[..., 1] < 35) & (hh[..., 2] > 170)
    if r.sum() < 500 or bl.sum() < 200: return etq
    rose_s, blanc_s = np.median(z[r], 0), np.median(z[bl], 0)
    er = (etq[..., 2] > 150) & (etq[..., 1] < 80); eb = etq.min(2) > 225
    if er.sum() < 50 or eb.sum() < 50: return etq
    rose_e, blanc_e = np.median(etq[er], 0), np.median(etq[eb], 0)
    g = (blanc_s - rose_s) / np.maximum(blanc_e - rose_e, 1); out = etq * g + (rose_s - g * rose_e)
    v = z.mean(2); prof = np.array([np.median(v[:, c][r[:, c]]) if r[:, c].sum() > 20 else np.nan for c in range(z.shape[1])]); ok = ~np.isnan(prof)
    if ok.sum() > 10:
        prof = np.interp(np.arange(len(prof)), np.where(ok)[0], prof[ok]); prof = cv2.GaussianBlur(prof[None, :].astype(np.float32), (0, 0), 3)[0]
        prof = prof / np.median(prof[len(prof) // 3: 2 * len(prof) // 3]); out = out * np.clip(prof, 0.6, 1.15)[None, :, None]
    return np.clip(out, 0, 255)


def geometrie(top, L, R):
    w = R - L; h = A.ratio * w
    x0, y0, x1, y1 = max(0, int(np.floor(L))), max(0, int(np.floor(top))), min(W, int(np.ceil(R))), min(H, int(np.ceil(top + h)))
    xx = np.arange(x0, x1) + 0.5; yy = np.arange(y0, y1) + 0.5
    a = np.clip(np.minimum(yy - top, top + h - yy) + 0.5, 0, 1)[:, None] * np.clip(np.minimum(xx - L, R - xx) + 0.5, 0, 1)[None, :]
    return x0, y0, x1, y1, a, w, h


def etiquette_posee(f_ref, top, L, R, flou=0):
    """étiquette propre au rectangle (sous-pixel), teintée d'après f_ref ; renvoie (x0,y0,x1,y1, image, alpha)."""
    if OPT.get('teinte') == 'bouchon' or OPT.get('douceur'):
        x0, y0, x1, y1, a, w, h = geometrie(top, L, R)
        if y1 <= y0 or x1 <= x0: return None
        M = np.float32([[w / ETQ.shape[1], 0, L - x0], [0, h / ETQ.shape[0], top - y0]])
        big = cv2.warpAffine(ETQ, M, (x1 - x0, y1 - y0), flags=cv2.INTER_AREA, borderMode=cv2.BORDER_REPLICATE)
        if OPT.get('courbure'):  # pot vu d'un peu au-dessus : les lignes de l'étiquette s'arrondissent vers le bas au milieu
            hh, ww = big.shape[:2]; u = (np.arange(ww) + x0 + 0.5 - (L + R) / 2) / (w / 2); dy = OPT['courbure'] * h * (1 - np.clip(u, -1, 1) ** 2)
            mx, my = np.meshgrid(np.arange(ww, dtype=np.float32), np.arange(hh, dtype=np.float32)); my = my - dy[None, :].astype(np.float32)
            big = cv2.remap(big, mx, my, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
            yy = np.arange(hh)[:, None] + y0 + 0.5; top_c = top + dy[None, :]; bot_c = top + h + dy[None, :]
            if OPT.get('arrondi_bas'):  # bas du pot plus arrondi que le haut : coins du bas remontés, étiquette tassée en douceur vers les bords (pas de coins carrés)
                s = 1 - OPT['arrondi_bas'] * np.clip(u, -1, 1) ** 2; t0 = (top - y0 + dy)[None, :]
                my0 = np.arange(hh, dtype=np.float32)[:, None] + np.zeros((1, ww), np.float32)
                big = cv2.remap(big, mx, (t0 + (my0 - t0) / s[None, :]).astype(np.float32), cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
                bot_c = top_c + h * s[None, :]
            a = np.clip(np.minimum(yy - top_c, bot_c - yy) + 0.5, 0, 1) * np.clip(1.6 * (1 - np.abs(np.clip(u, -1, 1))) * w / 6, 0, 1)[None, :]
        if OPT.get('douceur'): big = cv2.GaussianBlur(big, (0, 0), OPT['douceur'])
        if OPT.get('bord_doux'): a = cv2.GaussianBlur(np.asarray(a, np.float32), (0, 0), OPT['bord_doux'])  # bords de l'étiquette aussi doux que l'image (pas de découpe nette)
        if isinstance(flou, tuple) and max(flou) > 1.5:  # pot qui bouge vite : même flou de mouvement que l'image
            big = cv2.blur(big, (max(1, int(flou[0]) | 1), max(1, int(flou[1]) | 1)))
        big = teinte_bouchon(big, f_ref, top, L, R) if OPT.get('teinte') == 'bouchon' else teinte(big, f_ref, x0, y0, x1, y1)
        # ombre du cylindre : bords un peu plus sombres
        xx = (np.arange(x1 - x0) + x0 + 0.5 - (L + R) / 2) / (w / 2); big = big * np.clip(1 - 0.18 * np.abs(xx) ** 3, 0.6, 1)[None, :, None]
        return x0, y0, x1, y1, big, a
    x0, y0, x1, y1, a, w, h = geometrie(top, L, R)
    if y1 <= y0 or x1 <= x0: return None
    M = np.float32([[w / ETQ.shape[1], 0, L - x0], [0, h / ETQ.shape[0], top - y0]])
    big = cv2.warpAffine(ETQ, M, (x1 - x0, y1 - y0), flags=cv2.INTER_AREA, borderMode=cv2.BORDER_REPLICATE)
    if flou > 1: big = cv2.blur(big, (1, int(flou) | 1))
    return x0, y0, x1, y1, teinte(big, f_ref, x0, y0, x1, y1), a


def poser(f, k, top, L, R, fond_propre=None, flou=0):
    flou = flou if isinstance(flou, tuple) else flou
    e = etiquette_posee(f if fond_propre is None else fond_propre, top, L, R, flou)
    if e is None: return f
    x0, y0, x1, y1, big, a = e
    if OPT.get('masque') == 'couleur':  # l'étiquette neuve seulement là où l'ancienne se voit (rose ou blanc) : doigts et main devant
        hs = cv2.cvtColor(f[y0:y1, x0:x1], cv2.COLOR_BGR2HSV).astype(np.int16)
        etq = (((hs[..., 0] > 150) | (hs[..., 0] < 5)) & (hs[..., 1] > 70) & (hs[..., 2] > 60)) | ((hs[..., 1] < 45) & (hs[..., 2] > 140))
        etq = cv2.morphologyEx(etq.astype(np.uint8), cv2.MORPH_CLOSE, np.ones((5, 5), np.uint8))
        # trous fermés (texte pâle et flou de l'ancienne étiquette, ni rose ni blanc) : rebouchés ; les doigts viennent du bord, ils restent
        x_ = cv2.copyMakeBorder(etq * 255, 1, 1, 1, 1, cv2.BORDER_CONSTANT, 0); cv2.floodFill(x_, None, (0, 0), 128); etq = (x_[1:-1, 1:-1] != 128).astype(np.uint8)
        occ = 1 - cv2.morphologyEx(etq, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8)).astype(np.float32)
    elif fond_propre is not None:  # main, craie : écart avec le pot sans rien devant (médiane du plan)
        # ce qui passe devant : la main repérée à sa couleur (peau en YCrCb, nettement à part du rose et du blanc de l'étiquette),
        # la manche (noire), la craie tenue (blanche, collée aux doigts, là où l'étiquette neuve n'est pas blanche) ; bords doux
        z = f[y0:y1, x0:x1]; ycc = cv2.cvtColor(z, cv2.COLOR_BGR2YCrCb).astype(np.float32); Y, Cr, Cb = ycc[..., 0], ycc[..., 1], ycc[..., 2]
        peau = np.clip((170 - Cr) / 4, 0, 1) * np.clip((Cr - 144) / 4, 0, 1) * np.clip((118 - Cb) / 4, 0, 1) * np.clip((Y - 70) / 20, 0, 1)  # main FB1464 : Cr 154-158, Cb 109-111 ; étiquette : Cb >= 120
        manche = np.clip((50 - Y) / 15, 0, 1) * (np.abs(z.astype(np.int16) - fond_propre[y0:y1, x0:x1].astype(np.int16)).max(2) > 30)
        main = np.maximum(peau, manche)
        mb = cv2.morphologyEx((main > 0.5).astype(np.uint8), cv2.MORPH_CLOSE, np.ones((5, 5), np.uint8))
        n_, lb_, st_, _ = cv2.connectedComponentsWithStats(mb)
        garde = np.isin(lb_, [j for j in range(1, n_) if st_[j, 4] >= 400]).astype(np.float32)
        main = np.maximum(main * cv2.dilate(garde, np.ones((7, 7), np.uint8)), garde)  # bords doux de la main, pas d'élargissement
        hs = cv2.cvtColor(z, cv2.COLOR_BGR2HSV).astype(np.int16)
        neuve_blanche = big.min(2) > 200
        craie = (hs[..., 1] < 25) & (hs[..., 2] > 215) & ~neuve_blanche & (cv2.dilate(garde, np.ones((13, 13), np.uint8)) > 0)
        occ = np.maximum(main, craie.astype(np.float32))
        occ = cv2.GaussianBlur(cv2.dilate(occ, np.ones((3, 3), np.uint8)), (0, 0), 1.5)
    else:  # pot qui entre en glissant, seul (pas de main) : rien devant, sauf le sous-titre (redessiné ou gardé ci-dessous)
        occ = np.zeros((y1 - y0, x1 - x0), np.float32)
    c = calque_de(k)
    if c is not None and fond_propre is not None:
        # sous-titre redessiné : retiré de l'écart (sinon gardé devant) puis reposé par-dessus le pot
        occ = occ * (1 - cv2.dilate(sous_titres_masque(f, x0, x1, y0, y1), np.ones((9, 9), np.uint8)))
    elif c is None:
        occ = np.maximum(occ, sous_titres_masque(f, x0, x1, y0, y1))
    a = a * (1 - np.clip(cv2.GaussianBlur(occ, (0, 0), 1.0), 0, 1))
    o = f.astype(np.float32); sl = o[y0:y1, x0:x1]; sl[:] = sl * (1 - a[..., None]) + big * a[..., None]
    if c is not None and c.arr is not None:  # sous-titre posé seulement sur le pot (ailleurs l'original reste)
        rgb = o[..., ::-1].copy(); avant = rgb.copy(); c.pose(rgb)
        zone = np.zeros((H, W, 1), np.float32); zone[y0:y1, x0:x1, 0] = (a > 0.01)
        zone = cv2.GaussianBlur(cv2.dilate(zone[..., 0], np.ones((9, 9), np.uint8)), (0, 0), 2)[..., None]
        o = (avant * (1 - zone) + rgb * zone)[..., ::-1]
    return np.clip(o, 0, 255).astype(np.uint8)


# ------------------------------------------------------------------ 1) géométrie et pot « propre » de chaque plan
G = []
OPT.update(CF.get('options', {}))
for n, pl in enumerate(PL):
    a, b = pl['images']; Z = pl.get('zone')
    if pl.get('mode') == 'suivi':  # pot tenu ou posé par une main : position mesurée à chaque image (lissée)
        M_ = {}
        for k in range(a, b + 1):
            r = mesure(lire(k), Z)
            if r: M_[k] = r
        kk = sorted(M_); arr = np.array([M_[k] for k in kk])
        tt = np.stack([np.interp(range(a, b + 1), kk, arr[:, i]) for i in range(3)], 1)
        lis = pl.get('lissage', 1); tt = np.array([np.median(tt[max(0, i - lis):i + lis + 1], 0) for i in range(len(tt))])
        G.append(dict(a=a, b=b, mode='suivi', pos=tt, masque=pl.get('masque', OPT.get('masque')))); print(f'plan {n} {a}-{b} suivi : {len(kk)}/{b - a + 1} mesures', flush=True)
    elif pl.get('mode') == 'glisse':
        L, R = pl['gauche_droite']; tops = {}
        for k in range(a, b + 1):
            r = mesure(lire(k), Z)
            if r: tops[k] = r[0]
        kk = sorted(tops); tt = np.interp(range(a, b + 1), kk, [tops[k] for k in kk])
        G.append(dict(a=a, b=b, mode='glisse', L=L, R=R, tops=tt)); print(f'plan {n} {a}-{b} glisse : haut {tt[0]:.0f} -> {tt[-1]:.0f}', flush=True)
    else:
        ech = np.linspace(a, b, min(41, b - a + 1)).astype(int); mes, imgs = [], []
        for k in ech:
            f = lire(k); imgs.append(f); r = mesure(f, Z)
            if r: mes.append(r)
        top, L, R = np.median(np.array(mes), 0); fond = np.median(np.stack(imgs), 0).astype(np.uint8)
        G.append(dict(a=a, b=b, mode='fixe', top=top, L=L, R=R, fond=fond))
        print(f'plan {n} {a}-{b} fixe : haut {top:.1f} gauche {L:.1f} droite {R:.1f} ({len(mes)}/{len(ech)} mesures)', flush=True)
FONDUS = CF.get('fondus', [])


def corrige(f, k):
    for fd in FONDUS:  # fondu enchaîné : chaque pot corrigé à hauteur de sa part dans l'image
        a, b = fd['images']
        if a <= k <= b:
            P, Q = G[fd['de']], G[fd['vers']]; Ff = f.astype(np.float32)
            # part du plan d'arrivée, mesurée sur les deux étiquettes
            zs = []
            for g in (P, Q):
                x0, y0, x1, y1, _, _, _ = geometrie(g['top'], g['L'], g['R']); zs.append((slice(y0, y1), slice(x0, x1)))
            num = den = 0.0
            for z in zs:
                d = Q['fond'][z].astype(np.float32) - P['fond'][z].astype(np.float32); num += (d * (Ff[z] - P['fond'][z])).sum(); den += (d * d).sum()
            t = float(np.clip(num / max(den, 1), 0, 1))
            # dans les deux étiquettes, l'image du fondu est refaite avec les deux pots propres (l'ancienne étiquette n'apparaît plus)
            C = (1 - t) * poser(P['fond'], -1, P['top'], P['L'], P['R'], P['fond']).astype(np.float32) + t * poser(Q['fond'], -1, Q['top'], Q['L'], Q['R'], Q['fond']).astype(np.float32)
            M = np.zeros((H, W), np.float32)
            for z in zs: M[z] = 1
            M = cv2.GaussianBlur(cv2.dilate(M, np.ones((13, 13), np.uint8)), (0, 0), 3)[..., None]
            out = Ff * (1 - M) + C * M
            return np.clip(out, 0, 255).astype(np.uint8), f'fondu t={t:.2f}'
    for g in G:
        if g['a'] <= k <= g['b']:
            if g['mode'] == 'fixe': return poser(f, k, g['top'], g['L'], g['R'], g['fond']), None
            if g['mode'] == 'suivi':
                P_ = g['pos']; i = k - g['a']; t_, L_, R_ = P_[i]; j0, j1 = max(i - 1, 0), min(i + 1, len(P_) - 1)
                v = np.abs(P_[j1] - P_[j0]) / max(j1 - j0, 1)
                m0 = OPT.get('masque'); OPT['masque'] = g['masque']  # masque propre à chaque plan (« couleur » quand une main passe devant, « aucun » sinon)
                r_ = poser(f, k, t_, L_, R_, None, flou=(0.8 * v[1], 0.8 * v[0])); OPT['masque'] = m0
                return r_, None
            i = k - g['a']; tt = g['tops']; v = abs(tt[min(i + 1, len(tt) - 1)] - tt[max(i - 1, 0)]) / 2
            return poser(f, k, tt[i], g['L'], g['R'], None), None  # pas de flou : l'original est net
    return f, None


if A.apercu:
    os.makedirs(A.apercu, exist_ok=True)
    ks = sorted({k for g in G for k in (g['a'], (g['a'] + g['b']) // 2, g['b'])} | {k for fd in FONDUS for k in range(fd['images'][0], fd['images'][1] + 1)}
                | {k for (a, b) in CALQUES for k in (a, (a + b) // 2)})
    if A.images: ks = [int(v) for v in A.images.split(',')]
    for k in ks:
        f = lire(k); g, info = corrige(f, k)
        cv2.imwrite(f'{A.apercu}/{k}.jpg', np.hstack([f, g])[200:1700]); print(k, info or '')
    sys.exit()

# ------------------------------------------------------------------ 2) toute la vidéo, son copié
if A.segment:  # seulement les images des plans, sans perte
    debut, fin = min(g['a'] for g in G), max(g['b'] for g in G)
    w = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
                          '-c:v', 'libx264', '-qp', '0', '-preset', 'ultrafast', '-pix_fmt', 'yuv444p', A.sortie], stdin=subprocess.PIPE)
    for k in range(debut, fin + 1):
        f, _ = corrige(lire(k), k); w.stdin.write(np.ascontiguousarray(f).tobytes())
    w.stdin.close(); w.wait(); print(f'segment {debut}-{fin} sans perte ->', A.sortie); sys.exit()
w = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-', '-i', A.video,
                      '-map', '0:v', '-map', '1:a?', '-c:v', 'libx264', '-preset', 'slow', '-crf', '18', '-maxrate', A.maxrate, '-bufsize', str(2 * int(A.maxrate.rstrip('k'))) + 'k',
                      '-profile:v', 'high', '-pix_fmt', 'yuv420p', '-c:a', 'copy', '-movflags', '+faststart', A.sortie], stdin=subprocess.PIPE)
cap.set(cv2.CAP_PROP_POS_FRAMES, 0); k = 0; modif = 0
debut, fin = min(g['a'] for g in G), max(g['b'] for g in G)
while True:
    ok, f = cap.read()
    if not ok: break
    if debut <= k <= fin:
        f, _ = corrige(f, k); modif += 1
    w.stdin.write(np.ascontiguousarray(f).tobytes()); k += 1
w.stdin.close(); w.wait(); print(k, 'images,', modif, 'retouchées ->', A.sortie)
