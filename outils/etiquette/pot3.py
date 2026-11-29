"""Étiquette v3 : le pot concurrent est repéré sur CHAQUE image (tache rose de l'étiquette d'origine, rectangle qui l'entoure),
l'étiquette de l'élève est posée sur toute la largeur du pot, avec la COULEUR, l'OMBRE et la DOUCEUR du pot d'origine.
Fonctions utilisées par etiquette.py (mode "pot") et par les essais."""
import numpy as np, cv2


def rose_mask(z):
    z = z.astype(np.int16); R, G, B = z[..., 0], z[..., 1], z[..., 2]
    return ((R - G > 45) & (R > 1.3 * G) & (R > 70) & (R > B + 10)).astype(np.uint8)


def rect_pot(f360, zone, centre=None, ouvrir=5, fermer=9):
    """rectangle (4 coins HG HD BD BG, haut = vers le bouchon) de l'étiquette rose d'origine dans la zone, ou None"""
    x0, y0, x1, y1 = zone
    m = rose_mask(f360[y0:y1, x0:x1])
    m = cv2.morphologyEx(m, cv2.MORPH_OPEN, np.ones((ouvrir, ouvrir), np.uint8))  # retire la fermeture éclair rose (fine)
    m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, np.ones((fermer, fermer), np.uint8))  # recolle les morceaux coupés par les lettres/doigts
    n, lab, st, cen = cv2.connectedComponentsWithStats(m)
    if n < 2: return None
    if centre is None: i = 1 + int(np.argmax(st[1:, cv2.CC_STAT_AREA]))
    else:
        c = np.array(centre) - [x0, y0]
        cand = [j for j in range(1, n) if st[j, cv2.CC_STAT_AREA] > 0.3 * st[1:, cv2.CC_STAT_AREA].max()]
        i = min(cand, key=lambda j: np.linalg.norm(cen[j] - c))
    pts = cv2.findNonZero((lab == i).astype(np.uint8)) + np.array([x0, y0])
    (cx, cy), (w, h), a = cv2.minAreaRect(pts.astype(np.float32))
    box = cv2.boxPoints(((cx, cy), (w, h), a))
    # ordre : on veut le côté « haut » (bouchon) en haut ; pot à peu près vertical : le haut = les 2 points les plus hauts
    box = box[np.argsort(box[:, 1])]; haut = box[:2][np.argsort(box[:2, 0])]; bas = box[2:][np.argsort(box[2:, 0])]
    return np.array([haut[0], haut[1], bas[1], bas[0]], np.float32), int(st[i, cv2.CC_STAT_AREA])


def lab(x): return cv2.cvtColor(np.clip(x, 0, 255).astype(np.uint8), cv2.COLOR_RGB2LAB).astype(np.float32)


def poser(f, quad, tex, tq, bas, os_mask=None, douceur=0.45, marge=1.04, courbe=True, accent=0.0):
    """f : image (uint8, taille finale) ; quad : coins de la partie rose sur f ; tex : photo de l'élève (float RGB) ;
    tq : coins de la partie rose sur la photo ; bas : bas de la zone collée sur la photo (bande blanche comprise)"""
    H, W = f.shape[:2]
    zone = np.array([tq[0], tq[1], [tq[2][0], bas], [tq[3][0], bas]], np.float32)
    # un peu plus large que le rose d'origine (le bord du pot)
    c = quad.mean(0); q = c + (quad - c) * marge
    Ht = cv2.getPerspectiveTransform(tq, q.astype(np.float32))
    coins = cv2.perspectiveTransform(zone[None], Ht)[0]
    larg = np.linalg.norm(coins[1] - coins[0]); r = max(0.05, min(1.0, douceur * larg / (zone[1][0] - zone[0][0])))
    small = cv2.resize(tex, None, fx=r, fy=r, interpolation=cv2.INTER_AREA)  # même douceur que la vidéo
    Hr = Ht @ np.linalg.inv(np.diag([r, r, 1.0]))
    wt = cv2.warpPerspective(small, Hr, (W, H), flags=cv2.INTER_CUBIC)
    tr = rose_mask(tex).astype(np.float32); trw = cv2.warpPerspective(cv2.resize(tr, None, fx=r, fy=r, interpolation=cv2.INTER_AREA), Hr, (W, H))
    mz = np.zeros((H, W), np.uint8); cv2.fillConvexPoly(mz, coins.astype(np.int32), 1)
    if courbe:
        ro = cv2.morphologyEx(rose_mask(f), cv2.MORPH_CLOSE, np.ones((9, 9), np.uint8)) & cv2.dilate(mz, np.ones((15, 15), np.uint8))
        xs = np.where(ro.any(0))[0]
        if len(xs) > 20:
            xa, xb = xs.min(), xs.max(); cols = np.arange(xa + int(0.12 * (xb - xa)), xb - int(0.12 * (xb - xa)))
            yt = np.array([np.argmax(ro[:, x] > 0) for x in cols], np.float32)
            ok = np.abs(yt - np.median(yt)) < 0.08 * larg  # colonnes cachées par un doigt écartées
            if ok.sum() > 10:
                a2, a1, a0 = np.polyfit(cols[ok], yt[ok], 2)
                xx = np.arange(W, dtype=np.float32); par = a2 * xx ** 2 + a1 * xx + a0
                corde = par[xa] + (par[xb] - par[xa]) * (xx - xa) / max(1, xb - xa)
                dcol = np.clip(par - corde, -0.06 * larg, 0.06 * larg); dcol[:xa] = 0; dcol[xb:] = 0
                my, mx = np.mgrid[0:H, 0:W].astype(np.float32); my = my - dcol[None, :]
                wt = cv2.remap(wt, mx, my, cv2.INTER_LINEAR)
                trw = cv2.remap(trw, mx, my, cv2.INTER_LINEAR)
                mz = cv2.remap(mz, mx, my, cv2.INTER_NEAREST)
    ff = f.astype(np.float32)
    so = rose_mask(f).astype(bool) & (mz > 0)  # rose d'origine visible (sans lettres)
    st_ = (trw > 0.6) & (mz > 0)
    if so.sum() < 30 or st_.sum() < 30: return f
    Lf, Lt = lab(ff), lab(wt)
    out = Lt.copy()
    # couleur : rose de l'élève ramené au rose de la scène (moyenne et écart de L, a, b)
    mo, so_ = Lf[so].mean(0), Lf[so].std(0) + 1e-3; mt, st2 = Lt[st_].mean(0), Lt[st_].std(0) + 1e-3
    k = np.array([0.6, 1.0, 1.0])  # garder un peu plus le contraste des lettres en L
    out = np.where(st_[..., None] | (trw[..., None] > 0.3), (Lt - mt) * (so_ / st2) ** k + mo, Lt)
    # partie blanche (bouchon, bande du bas) : même luminosité que le blanc d'origine
    wo = (mz > 0) & (ff.min(-1) > 150) & ((ff.max(-1) - ff.min(-1)) < 40); wtm = (mz > 0) & (wt.min(-1) > 170) & ~st_
    if wo.sum() > 30 and wtm.sum() > 30:
        out[..., 0] = np.where(wtm, Lt[..., 0] * (Lf[wo, 0].mean() / max(Lt[wtm, 0].mean(), 1)), out[..., 0])
    # ombre du pot : variation lente de la lumière d'origine sur le rose (lettres d'origine bouchées par la moyenne)
    sig = 0.12 * larg
    sm = so.astype(np.float32)
    Lsh = cv2.GaussianBlur(Lf[..., 0] * sm, (0, 0), sig) / np.maximum(cv2.GaussianBlur(sm, (0, 0), sig), 1e-3)
    Lsh = np.where(cv2.GaussianBlur(sm, (0, 0), sig) > 0.02, Lsh, Lf[so, 0].mean())
    out[..., 0] = out[..., 0] + (Lsh - Lf[so, 0].mean()) * 0.9
    new = cv2.cvtColor(np.clip(out, 0, 255).astype(np.uint8), cv2.COLOR_LAB2RGB).astype(np.float32)
    if accent > 0: new = np.clip(new + accent * (new - cv2.GaussianBlur(new, (0, 0), 1.2)), 0, 255)
    # masque : toute l'étiquette d'origine (zone collée limitée au pot), SAUF les doigts et leur ombre, qui restent devant.
    # Doigts = os beige : vert nettement au-dessus du bleu (G > B), alors que le rose et les lettres rosées ont G <= B.
    fi = ff.astype(np.int16); R_, G_, B_ = fi[..., 0], fi[..., 1], fi[..., 2]
    doigts = ((G_ - B_ > 6) & (R_ - B_ > 14) & (R_ > 60)).astype(np.uint8)
    kf = max(3, int(0.02 * larg)) | 1  # ouverture : enlève les traits fins des lettres d'origine (jaunies), garde les doigts (épais)
    doigts = cv2.morphologyEx(doigts, cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (kf, kf)))
    n_, lab_, st_d, _ = cv2.connectedComponentsWithStats(doigts)
    garde = np.zeros(n_, bool); garde[1:] = st_d[1:, cv2.CC_STAT_AREA] >= max(30, int(0.0004 * larg * larg))
    doigts = cv2.dilate(garde[lab_].astype(np.uint8), np.ones((3, 3), np.uint8))
    # pot : enveloppe du rose d'origine + bande blanche neutre juste en dessous (pas le fond derrière le pot)
    rose_o = rose_mask(f)
    k = max(5, int(0.03 * larg)) | 1
    pot = cv2.morphologyEx(rose_o, cv2.MORPH_CLOSE, np.ones((k, k), np.uint8))
    cnts, _ = cv2.findContours((pot * mz).astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    env = np.zeros((H, W), np.uint8)
    for c_ in cnts:
        if cv2.contourArea(c_) > 0.02 * larg * larg: cv2.fillConvexPoly(env, cv2.convexHull(c_), 1)
    neutre = ((fi.min(-1) > 135) & ((fi.max(-1) - fi.min(-1)) < 30) & (G_ - B_ <= 6)).astype(np.uint8)
    blanc = cv2.morphologyEx(neutre, cv2.MORPH_CLOSE, np.ones((k, k), np.uint8)) & mz
    zone_pot = ((env > 0) | ((blanc > 0) & (cv2.dilate(env, np.ones((int(0.5 * larg) | 1, 3), np.uint8)) > 0))) & (mz > 0)
    # toute la zone de l'étiquette (pictogrammes de la bande blanche compris), un peu rentrée sur les bords, sauf les doigts
    # contour du pot d'origine : enveloppe du rose + bande blanche du bas (pas l'épaule blanche au-dessus du rose)
    ys_r = np.where(env.any(1))[0]
    sil = env.copy()
    if len(ys_r):
        ymid = int(ys_r.mean()); bl = blanc.copy(); bl[:ymid] = 0
        sil = cv2.dilate(env, np.ones((3, int(0.04 * larg) | 1), np.uint8)) | ((bl > 0) & (cv2.dilate(env, np.ones((int(0.5 * larg) | 1, 3), np.uint8)) > 0)).astype(np.uint8)
        cnt, _ = cv2.findContours(sil, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        sil = np.zeros_like(env)
        if cnt: cv2.fillConvexPoly(sil, cv2.convexHull(np.vstack(cnt)), 1)
    doigts2 = cv2.dilate(doigts, np.ones((max(3, int(0.008 * larg)) | 1,) * 2, np.uint8))
    garde = (doigts2 > 0) & ~((rose_mask(f) > 0) | ((R_ - G_ > 60) & (R_ > 120)))  # autour des doigts : on garde l'os, pas le rose/rouge d'origine
    al = cv2.GaussianBlur(((mz > 0) & (sil > 0) & ~garde).astype(np.float32), (0, 0), 1.0)[..., None]
    return np.clip(ff * (1 - al) + new * al, 0, 255).astype(np.uint8)


def rects_pots(f360, zone, aire_min=60, ouvrir=5, fermer=9):
    """toutes les étiquettes roses de la zone (plusieurs pots), même format que rect_pot"""
    x0, y0, x1, y1 = zone
    m = rose_mask(f360[y0:y1, x0:x1])
    m = cv2.morphologyEx(m, cv2.MORPH_OPEN, np.ones((ouvrir, ouvrir), np.uint8))
    m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, np.ones((fermer, fermer), np.uint8))
    n, lab, st, cen = cv2.connectedComponentsWithStats(m); out = []
    for i in range(1, n):
        if st[i, cv2.CC_STAT_AREA] < aire_min: continue
        w_, h_ = st[i, cv2.CC_STAT_WIDTH], st[i, cv2.CC_STAT_HEIGHT]
        if not (0.7 <= h_ / max(w_, 1) <= 2.5) or st[i, cv2.CC_STAT_AREA] < 0.5 * w_ * h_: continue  # pas la fermeture éclair (fine et longue)
        pts = cv2.findNonZero((lab == i).astype(np.uint8)) + np.array([x0, y0])
        box = cv2.boxPoints(cv2.minAreaRect(pts.astype(np.float32)))
        box = box[np.argsort(box[:, 1])]; haut = box[:2][np.argsort(box[:2, 0])]; bas = box[2:][np.argsort(box[2:, 0])]
        out.append(np.array([haut[0], haut[1], bas[1], bas[0]], np.float32))
    return out


def calibrer(f, quad, tex, tq, bas):
    """règle douceur/accent pour que l'étiquette posée ait la même netteté que l'étiquette d'origine (variance du laplacien)"""
    m = np.zeros(f.shape[:2], np.uint8); c = quad.mean(0); cv2.fillConvexPoly(m, (c + (quad - c) * 0.7).astype(np.int32), 1); m = m > 0
    lap = lambda a: cv2.Laplacian(cv2.cvtColor(a, cv2.COLOR_RGB2GRAY).astype(np.float32), cv2.CV_32F)[m].var()
    cible = lap(f); best = None
    for d, ac in ((0.35, 0), (0.45, 0), (0.6, 0), (0.8, 0), (1.2, 0), (1.2, 0.6), (1.2, 1.2), (1.2, 2.0)):
        v = lap(poser(f, quad, tex, tq, bas, douceur=d, accent=ac))
        e = abs(np.log(max(v, 1) / max(cible, 1)))
        if best is None or e < best[0]: best = (e, d, ac, v)
    return best[1], best[2], cible, best[3]
