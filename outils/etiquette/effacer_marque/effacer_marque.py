"""Efface un nom ou un logo de marque imprimé sur une surface unie (carton, boîte), image par image, en YUV420p.
Les pixels hors des zones restent identiques (alpha = 0 -> valeur d'origine exacte).
Lancé par effacer_marque.sh (flux yuv420p brut sur l'entrée standard). Réglages par variables :
LARGEUR, HAUTEUR (taille de la vidéo), ZONES (fichier .py qui définit Z = {numéro d'image: [(type, polygone), ...]}).
Types de zone : 'P' remplissage par le carton autour (membrane, sans bosse), 'R' modèle lisse ajusté,
'H' interpolation ligne par ligne (zone coincée entre un bord et du texte), 'F' enlever un voile sombre en gardant les lettres.
v1 (17/12/2026) : boîte « CozyKind » de la vidéo 7 du châle (exemple_zones_video7_cozykind.py).
v2 (17/12/2026) : sources yuv444p gardées en yuv444p (PIXFMT) ; type 'M' = masques image par image (effacer / garder) ;
'V' / 'L' = memes masques remplis colonne par colonne / ligne par ligne."""
import numpy as np, cv2, sys, os, importlib.util

W, H = int(os.environ.get('LARGEUR', 720)), int(os.environ.get('HAUTEUR', 1280))
PIXFMT = os.environ.get('PIXFMT', 'yuv420p')  # v2 : 'yuv444p' accepte (couleurs pleine resolution, rien n'est sous-echantillonne)
CS = 1 if PIXFMT == 'yuv444p' else 2  # facteur de sous-echantillonnage des couleurs
CW, CH = W // CS, H // CS
_spec = importlib.util.spec_from_file_location('zones', os.environ['ZONES'])
_zones = importlib.util.module_from_spec(_spec); _spec.loader.exec_module(_zones)
Z = _zones.Z
FS = W * H + 2 * CW * CH
ADD_GRAIN = False  # carton tres lisse (grain mesure ~0.1-0.5) : pas de bruit ajoute


def split(buf):
    a = np.frombuffer(buf, np.uint8)
    Y = a[:W * H].reshape(H, W)
    U = a[W * H:W * H + CW * CH].reshape(CH, CW)
    V = a[W * H + CW * CH:].reshape(CH, CW)
    return Y, U, V


def join(Y, U, V):
    return np.concatenate([Y.ravel(), U.ravel(), V.ravel()]).tobytes()


def poly_mask(pts, shape=(H, W)):
    m = np.zeros(shape, np.uint8)
    cv2.fillPoly(m, [np.array(pts, np.int32)], 1)
    return m


def zone_mask(k, pts):
    """v2 : type 'M' = masques calcules image par image : pts = (x0, y0, E, K), E = a effacer, K = a garder
    (texte garde, bords) ; les autres types : polygone."""
    if k in ('M', 'V', 'L'):
        x0, y0, E, K = pts
        M = np.zeros((H, W), np.uint8)
        Kf = np.zeros((H, W), np.uint8)
        M[y0:y0 + E.shape[0], x0:x0 + E.shape[1]] = E
        Kf[y0:y0 + K.shape[0], x0:x0 + K.shape[1]] = K
        return M, Kf
    return poly_mask(pts), None


def disk(r):
    return cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * r + 1, 2 * r + 1))


def fit_quad(xs, ys, vals, x0, y0, sc):
    """Ajustement robuste d'une surface quadratique."""
    X = (xs - x0) / sc
    Yc = (ys - y0) / sc
    A = np.stack([np.ones_like(X), X, Yc, X * X, X * Yc, Yc * Yc], 1)
    keep = np.ones(len(vals), bool)
    c = None
    for _ in range(4):
        if keep.sum() < 12:
            break
        c, *_ = np.linalg.lstsq(A[keep], vals[keep], rcond=None)
        r = vals - A @ c
        s = max(1.0, 2.5 * r[keep].std())
        keep = np.abs(r) < s
    return c


def eval_quad(c, X, Yc, x0, y0, sc):
    X = (X - x0) / sc
    Yc = (Yc - y0) / sc
    return c[0] + c[1] * X + c[2] * Yc + c[3] * X * X + c[4] * X * Yc + c[5] * Yc * Yc


def paper_model(Y, U, V, M, ring_out=18, ring_in=2, excl=None):
    """Modele lisse du carton (Y pleine resolution, U/V demi-resolution) autour du masque M."""
    ring = cv2.dilate(M, disk(ring_out)) & (1 - cv2.dilate(M, disk(ring_in)))
    if excl is not None:
        ring &= (1 - excl)
    yy, xx = np.nonzero(ring)
    Uf = (U if CS == 1 else cv2.resize(U, (W, H), interpolation=cv2.INTER_NEAREST)).astype(np.float32)
    Vf = (V if CS == 1 else cv2.resize(V, (W, H), interpolation=cv2.INTER_NEAREST)).astype(np.float32)
    yv = Y[yy, xx].astype(np.float32)
    uv = Uf[yy, xx]
    vv = Vf[yy, xx]
    bright = yv > min(150, np.percentile(yv, 60))  # v2 : carton dans l'ombre (plus sombre que 150) accepte
    mY, mU, mV = np.median(yv[bright]), np.median(uv[bright]), np.median(vv[bright])
    ok = (np.abs(yv - mY) < 14) & (np.abs(uv - mU) < 5) & (np.abs(vv - mV) < 5)
    x0, y0 = xx.mean(), yy.mean()
    sc = 50.0
    cY = fit_quad(xx[ok].astype(np.float32), yy[ok].astype(np.float32), yv[ok], x0, y0, sc)
    # residu (grain) dans l'anneau
    # grain = partie fine (passe-haut) du carton dans l'anneau
    Yf = Y.astype(np.float32)
    hp = Yf - cv2.GaussianBlur(Yf, (0, 0), 2.0)
    grain = float(1.4826 * np.median(np.abs(hp[yy[ok], xx[ok]])))
    # chroma : coordonnees demi-resolution
    cU = fit_quad(xx[ok] / CS, yy[ok] / CS, uv[ok], x0 / CS, y0 / CS, sc / CS)
    cV = fit_quad(xx[ok] / CS, yy[ok] / CS, vv[ok], x0 / CS, y0 / CS, sc / CS)
    GY, GX = np.mgrid[0:H, 0:W].astype(np.float32)
    gy, gx = np.mgrid[0:CH, 0:CW].astype(np.float32)
    PY = eval_quad(cY, GX, GY, x0, y0, sc)
    PU = eval_quad(cU, gx, gy, x0 / CS, y0 / CS, sc / CS)
    PV = eval_quad(cV, gx, gy, x0 / CS, y0 / CS, sc / CS)
    return PY, PU, PV, grain, int(ok.sum())


def feather(M, grow=1, sigma=1.0):
    a = cv2.dilate(M, disk(grow)).astype(np.float32) if grow > 0 else M.astype(np.float32)
    a = cv2.GaussianBlur(a, (0, 0), sigma)
    a = np.maximum(a, M.astype(np.float32))
    a[a < 0.02] = 0
    return a


def chroma_alpha(a):
    return a if CS == 1 else cv2.resize(a, (CW, CH), interpolation=cv2.INTER_AREA)


def row_interp(orig, P, A, n=4, sig=1.0):
    """Corrige le modele P ligne par ligne : residu (orig-P) pris juste a gauche et juste a droite
    de la zone A, interpole lineairement a travers (zones longues et fines)."""
    r = orig.astype(np.float32) - P
    corr = np.zeros_like(P)
    rows = np.nonzero(A.any(1))[0]
    rl, rr, xl, xr = [], [], [], []
    for y in rows:
        xs = np.nonzero(A[y])[0]
        a0, a1 = xs.min(), xs.max()
        xl.append(a0); xr.append(a1)
        rl.append(np.median(r[y, max(a0 - n, 0):a0]))
        rr.append(np.median(r[y, a1 + 1:a1 + 1 + n]))
    rl = cv2.GaussianBlur(np.array(rl, np.float32).reshape(-1, 1), (1, 0), sig).ravel() if len(rl) > 2 else np.array(rl)
    rr = cv2.GaussianBlur(np.array(rr, np.float32).reshape(-1, 1), (1, 0), sig).ravel() if len(rr) > 2 else np.array(rr)
    for j, y in enumerate(rows):
        x = np.arange(xl[j], xr[j] + 1)
        t = (x - xl[j]) / max(xr[j] - xl[j], 1)
        corr[y, xl[j]:xr[j] + 1] = rl[j] + (rr[j] - rl[j]) * t
    return corr


def harmonic_corr(orig, P, A, tol, absolute=False, extra_bad=None):
    """Residu (orig-P) prolonge dans la zone A par interpolation harmonique (Laplace) depuis les pixels
    du bord qui sont du carton (|residu| < tol) ; les pixels de bord qui ne sont pas du carton sont ignores."""
    import scipy.sparse as sp
    import scipy.sparse.linalg as spl
    r = orig.astype(np.float32) - P
    vsrc = orig.astype(np.float32) if absolute else r
    h, w = A.shape
    ok = (np.abs(r) < tol)
    bad = cv2.dilate((~ok).astype(np.uint8), disk(2)) > 0
    ok = ok & (~bad) & (~A)
    if extra_bad is not None:  # v2 : pixels a ne jamais prendre comme bord (texte garde, bord de boite)
        ok &= ~extra_bad
    idx = -np.ones((h, w), np.int64)
    ys, xs = np.nonzero(A)
    N = len(ys)
    idx[ys, xs] = np.arange(N)
    rows, cols, vals = [], [], []
    diag = np.zeros(N, np.float64)
    rhs = np.zeros(N, np.float64)
    for dy, dx in ((-1, 0), (1, 0), (0, -1), (0, 1)):
        qy, qx = ys + dy, xs + dx
        inside = (qy >= 0) & (qy < h) & (qx >= 0) & (qx < w)
        qy2, qx2 = np.clip(qy, 0, h - 1), np.clip(qx, 0, w - 1)
        unk = inside & A[qy2, qx2]
        kn = inside & ok[qy2, qx2]
        diag += unk | kn
        rows.append(np.nonzero(unk)[0]); cols.append(idx[qy2[unk], qx2[unk]]); vals.append(-np.ones(unk.sum()))
        rhs[kn] += vsrc[qy2[kn], qx2[kn]]
    # v2 : petit lien vers le modele lisse du carton : un pixel (ou un ilot) sans aucun voisin de carton
    # prenait la valeur 0 (point noir) ; il prend maintenant la valeur du modele. Effet nul ailleurs (1e-3).
    eps = 1e-3
    diag += eps
    rhs += eps * (P[ys, xs] if absolute else 0.0)
    rows.append(np.arange(N)); cols.append(np.arange(N)); vals.append(diag)
    Mx = sp.csr_matrix((np.concatenate(vals), (np.concatenate(rows), np.concatenate(cols))), shape=(N, N))
    sol = spl.spsolve(Mx, rhs)
    corr = np.zeros((h, w), np.float32)
    corr[ys, xs] = sol
    if absolute:  # renvoie directement le remplissage (membrane des valeurs du bord)
        out = P.copy()
        out[ys, xs] = sol
        return out
    return corr


def col_fill(img, E, n=2, sig=1.5):
    """v2 : remplit chaque colonne de E (bande fine et longue, ex. nom ecrase sur un couvercle qui bascule)
    par une droite entre le carton juste au-dessus (n lignes) et juste en dessous (n lignes) ;
    les valeurs de depart et d'arrivee sont lissees d'une colonne a l'autre (pas de rayures)."""
    out = img.copy()
    cols = np.nonzero(E.any(0))[0]
    if len(cols) == 0:
        return out
    segs = []
    for x in cols:
        ys = np.nonzero(E[:, x])[0]
        brk = np.nonzero(np.diff(ys) > 1)[0]
        starts = np.r_[ys[0], ys[brk + 1]]; ends = np.r_[ys[brk], ys[-1]]
        for a0, a1 in zip(starts, ends):
            top = img[max(a0 - n, 0):a0, x].mean(); bot = img[a1 + 1:a1 + 1 + n, x].mean()
            segs.append([x, a0, a1, top, bot])
    S = np.array(segs, np.float64)
    if len(S) > 4:  # valeur de bord aberrante (bord de boite colle au texte) -> mediane des colonnes voisines
        o = np.argsort(S[:, 0], kind='stable')
        for j in (3, 4):
            v = S[o, j]
            med = np.array([np.median(v[max(i - 7, 0):i + 8]) for i in range(len(v))])
            bad = np.abs(v - med) > 10
            v[bad] = med[bad]
            S[o, j] = v
    if len(S) > 2:  # lissage horizontal des valeurs de bord
        o = np.argsort(S[:, 0], kind='stable')
        for j in (3, 4):
            v = S[o, j].astype(np.float32).reshape(-1, 1)
            S[o, j] = cv2.GaussianBlur(v, (1, 0), sig).ravel()
    for x, a0, a1, top, bot in S:
        x, a0, a1 = int(x), int(a0), int(a1)
        t = (np.arange(a0, a1 + 1) - (a0 - 0.5)) / (a1 - a0 + 2)
        out[a0:a1 + 1, x] = top + (bot - top) * t
    return out


def process(buf, zones, seed=7, debug=None):
    Y0, U0, V0 = split(buf)
    Y = Y0.astype(np.float32)
    U = U0.astype(np.float32)
    V = V0.astype(np.float32)
    allR = np.zeros((H, W), np.uint8)
    for k, pts in zones:
        if k in ('R', 'H', 'P', 'M', 'V', 'L'):
            allR |= zone_mask(k, pts)[0]
    # 1) zones F : enlever l'assombrissement doux (bande floue) en gardant les lettres
    for k, pts in zones:
        if k != 'F':
            continue
        M = poly_mask(pts)
        PY, PU, PV, grain, n = paper_model(Y0, U0, V0, M, excl=allR)
        lum = Y0.astype(np.float32)
        clo = cv2.morphologyEx(lum, cv2.MORPH_CLOSE, disk(4))
        L = ((clo - lum) > 6).astype(np.uint8)
        L = cv2.dilate(L, disk(1))
        nl = (1 - L).astype(np.float32)
        s = 3.0
        BY = cv2.GaussianBlur(lum * nl, (0, 0), s) / np.maximum(cv2.GaussianBlur(nl, (0, 0), s), 1e-3)
        nlc = nl if CS == 1 else cv2.resize(nl, (CW, CH), interpolation=cv2.INTER_AREA)
        BU = cv2.GaussianBlur(U * nlc, (0, 0), s / CS) / np.maximum(cv2.GaussianBlur(nlc, (0, 0), s / CS), 1e-3)
        BV = cv2.GaussianBlur(V * nlc, (0, 0), s / CS) / np.maximum(cv2.GaussianBlur(nlc, (0, 0), s / CS), 1e-3)
        offY = np.clip(PY - BY, 0, 60)
        a = feather(M, 1, 1.0)
        ac = chroma_alpha(a)
        Y = Y + offY * a
        U = U + np.clip(PU - BU, -15, 15) * ac
        V = V + np.clip(PV - BV, -15, 15) * ac
        if debug is not None:
            debug.append(('F', n, grain))
    # 2) zones R : remplacer par le carton
    for k, pts in zones:
        if k not in ('R', 'H', 'P', 'M'):
            continue
        M, Kp = zone_mask(k, pts)
        Yc = np.clip(np.rint(Y), 0, 255).astype(np.uint8)
        Uc = np.clip(np.rint(U), 0, 255).astype(np.uint8)
        Vc = np.clip(np.rint(V), 0, 255).astype(np.uint8)
        PY, PU, PV, grain, n = paper_model(Yc, Uc, Vc, M, excl=(allR & (1 - M)))
        a = feather(M, 1, 1.0)
        if Kp is not None:  # v2 : rien ne bouge sur les pixels a garder (texte garde juste a cote, bord de la boite)
            a[Kp > 0] = 0
        ac = chroma_alpha(a)
        if k == 'P':
            # remplissage harmonique (membrane) depuis le carton du bord : jamais de bosse au milieu
            PY = harmonic_corr(Y, PY, a > 0, 7, absolute=True)
            PU = harmonic_corr(U, PU, ac > 0, 5, absolute=True)
            PV = harmonic_corr(V, PV, ac > 0, 5, absolute=True)
        if k == 'M':
            # v2 : meme membrane ; le bord ne prend jamais un pixel garde (K : texte garde, bord de boite, granit)
            # et la tolerance au modele est large (carton dans l'ombre ou en degrade : le modele lisse s'y trompe)
            # (K est deja le texte garde elargi d'un pixel : tout le reste du bord est du carton)
            lb = np.zeros((H, W), bool) if Kp is None else (Kp > 0)
            lbc = lb if CS == 1 else (cv2.resize(lb.astype(np.uint8), (CW, CH), interpolation=cv2.INTER_NEAREST) > 0)
            PY = harmonic_corr(Y, PY, a > 0, 1e9, absolute=True, extra_bad=lb)
            PU = harmonic_corr(U, PU, ac > 0, 1e9, absolute=True, extra_bad=lbc)
            PV = harmonic_corr(V, PV, ac > 0, 1e9, absolute=True, extra_bad=lbc)
        if k == 'H':
            PY = PY + row_interp(Y, PY, a > 0)
            PU = PU + row_interp(U, PU, ac > 0)
            PV = PV + row_interp(V, PV, ac > 0)
        g = 0.0
        if grain > 0.8 and ADD_GRAIN:
            rng = np.random.default_rng(seed)
            nz = cv2.GaussianBlur(rng.standard_normal((H, W)).astype(np.float32), (0, 0), 0.7)
            nz *= min(grain, 2.5) / max(nz.std(), 1e-6)
            g = nz
        Y = Y * (1 - a) + (PY + g) * a
        U = U * (1 - ac) + PU * ac
        V = V * (1 - ac) + PV * ac
        if debug is not None:
            debug.append(('R', n, grain))
    # 3) zones V (v2) : interpolation verticale colonne par colonne, sans fondu (E = pixels exacts a remplacer)
    # zones L (v2) : la meme chose ligne par ligne (carton a gauche et a droite du nom ; au-dessus un bord
    # de boite et en dessous du texte garde, qui fausseraient la membrane)
    for k, pts in zones:
        if k not in ('V', 'L'):
            continue
        M, Kp = zone_mask(k, pts)
        E = (M > 0) & ~(Kp > 0)
        Ec = E if CS == 1 else (cv2.resize(E.astype(np.uint8), (CW, CH), interpolation=cv2.INTER_NEAREST) > 0)
        if k == 'V':
            Y = np.where(E, col_fill(Y, E), Y)
            U = np.where(Ec, col_fill(U, Ec), U)
            V = np.where(Ec, col_fill(V, Ec), V)
        else:
            Y = np.where(E, col_fill(Y.T, E.T).T, Y)
            U = np.where(Ec, col_fill(U.T, Ec.T).T, U)
            V = np.where(Ec, col_fill(V.T, Ec.T).T, V)
    Yo = np.clip(np.rint(Y), 0, 255).astype(np.uint8)
    Uo = np.clip(np.rint(U), 0, 255).astype(np.uint8)
    Vo = np.clip(np.rint(V), 0, 255).astype(np.uint8)
    return join(Yo, Uo, Vo)


if __name__ == '__main__':
    # mode flux : lit du yuv420p brut sur stdin (toutes les images), ecrit sur stdout
    i = 0
    out = sys.stdout.buffer
    inp = sys.stdin.buffer
    while True:
        buf = inp.read(FS)
        if len(buf) < FS:
            break
        if i in Z:
            buf = process(buf, Z[i])
        out.write(buf)
        i += 1
    sys.stderr.write(f'images: {i}\n')
