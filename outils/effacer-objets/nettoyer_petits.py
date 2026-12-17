#!/usr/bin/env python3
"""sp06 : efface de très petits logos / lettres (bonnet, casque) image par image, sans LaMa.
Détection : chapeau haut-de-forme morphologique (traits clairs sur fond plus sombre = "clair", traits sombres sur fond clair = "sombre")
dans un rectangle de recherche, puis remplissage par cv2.inpaint (Telea) depuis les pixels voisins : surface unie, stable d'une image à l'autre.
Tout le reste de l'image est recopié tel quel. Sortie sans perte en RGB (libx264rgb -qp 0) : la base de l'IA reste identique à la source ailleurs.
Usage : python3 nettoyer_petits.py src.mp4 zones.json sortie.mp4 [--images dossier_png --seulement a-b]
zones.json : [{"nom", "images": [a, b], "rect": [x0, y0, x1, y1] ou "rects": {"<image>": [x0,y0,x1,y1], ...} (interpolés),
              "type": "clair"|"sombre", "noyau": 7, "seuil": 25, "marge": 1, "rayon": 3, "fixe": [[x0,y0,x1,y1], ...] (toujours effacé)}]
"""
import json, subprocess, sys, argparse, os
import numpy as np, cv2

ap = argparse.ArgumentParser()
ap.add_argument('entree'); ap.add_argument('zones'); ap.add_argument('sortie')
ap.add_argument('--images'); ap.add_argument('--seulement')
o = ap.parse_args()
W, H = 720, 1280
Z = json.load(open(o.zones))


def rect_de(z, i):
    if 'rect' in z:
        return z['rect']
    ks = sorted(int(k) for k in z['rects'])
    if i <= ks[0]:
        return z['rects'][str(ks[0])]
    if i >= ks[-1]:
        return z['rects'][str(ks[-1])]
    for a, b in zip(ks, ks[1:]):
        if a <= i <= b:
            t = (i - a) / (b - a)
            ra, rb = np.array(z['rects'][str(a)], float), np.array(z['rects'][str(b)], float)
            return [int(round(v)) for v in ra + t * (rb - ra)]


def surface(img, z, i):
    """Tache sombre sur une surface claire (écusson d'un bonnet blanc, logo d'un casque) : masque de la tache seulement,
    et remplissage tiré de la surface seule (le fond autour est protégé)."""
    from scipy import ndimage
    x0, y0, x1, y1 = rect_de(z, i)
    P = 14
    a0, b0, a1, b1 = max(0, x0 - P), max(0, y0 - P), min(W, x1 + P), min(H, y1 + P)
    sub = img[b0:b1, a0:a1]
    lum = cv2.cvtColor(sub, cv2.COLOR_RGB2GRAY).astype(int)
    sat = cv2.cvtColor(sub, cv2.COLOR_RGB2HSV)[..., 1].astype(int)
    surf = (lum >= z.get('lum_min', 185)) & (sat <= z.get('sat_max', 60))
    k = int(z.get('noyau', 11))
    sil = (lum >= z['lum_sil']) & (sat <= z.get('sat_max', 60)) if 'lum_sil' in z else surf
    ferme = cv2.morphologyEx(sil.astype(np.uint8), cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (k, k))) > 0
    ferme = ndimage.binary_fill_holes(ferme)
    med = np.median(lum[surf]) if surf.any() else 220
    feat = (lum < med - z.get('seuil', 20)) & ferme
    if 'lum_bas' in z:
        feat &= lum >= z['lum_bas']
    if z.get('retrait'):
        r = int(z['retrait'])
        feat &= cv2.erode(ferme.astype(np.uint8), cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * r + 1,) * 2)) > 0
    dedans = np.zeros_like(feat); dedans[y0 - b0:y1 - b0, x0 - a0:x1 - a0] = True
    feat &= dedans
    feat = ndimage.binary_fill_holes(feat)
    mg = int(z.get('marge', 1))
    if mg and feat.any():
        feat = cv2.dilate(feat.astype(np.uint8), cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * mg + 1,) * 2)) > 0
    feat &= ferme
    if z.get('y_min') is not None:
        feat[:max(0, z['y_min'] - b0)] = False
    if not feat.any():
        return img, 0
    # fond protégé : les pixels hors surface proches de la tache prennent la couleur médiane de la surface avant l'inpaint
    prot = sub.copy()
    pres = cv2.dilate(feat.astype(np.uint8), np.ones((13, 13), np.uint8)) > 0
    coul = np.median(sub[surf], axis=0) if surf.any() else np.array([220, 220, 220])
    hors = ~ferme if z.get('proteger') == 'silhouette' else (np.zeros_like(surf) if z.get('proteger') == 'aucun' else ~surf)
    prot[pres & hors & ~feat] = coul.astype(np.uint8)
    bande = int(z.get('adoucir', 0))
    mk = feat
    if bande:
        # anneau autour de la tache : rempli aussi, puis mélangé seulement là où l'original est plus sombre que le remplissage
        mk = (cv2.dilate(feat.astype(np.uint8), cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * bande + 1,) * 2)) > 0) & ferme
        if z.get('y_min') is not None:
            mk[:max(0, z['y_min'] - b0)] = False
        mk |= feat
    bgr = cv2.inpaint(cv2.cvtColor(prot, cv2.COLOR_RGB2BGR), mk.astype(np.uint8), int(z.get('rayon', 3)), cv2.INPAINT_TELEA)
    rem = cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB)
    out = img.copy()
    o2 = out[b0:b1, a0:a1]
    if bande:
        al = feat.astype(np.float32)
        dl = cv2.cvtColor(rem, cv2.COLOR_RGB2GRAY).astype(np.float32) - lum
        anneau = mk & ~feat
        al[anneau] = np.clip((dl[anneau] - 2) / 10, 0, 1)
        o2[:] = np.clip(o2 * (1 - al[..., None]) + rem * al[..., None] + 0.5, 0, 255).astype(np.uint8)
    else:
        o2[feat] = rem[feat]
    return out, int(feat.sum())


def fermeture(img, z, i):
    """Tache sombre plus petite que le noyau : la fermeture morphologique (par couleur) donne la surface sans la tache,
    avec le vrai profil des bords (bord du bonnet, bord du casque). Mélange progressif (alpha doux) selon l'écart de
    luminosité : pas d'anneau au bord de la zone effacée. Tout est limité au rectangle (et à la silhouette si lum_sil)."""
    from scipy import ndimage
    x0, y0, x1, y1 = rect_de(z, i)
    k = int(z.get('noyau', 11))
    P = k + 4
    a0, b0, a1, b1 = max(0, x0 - P), max(0, y0 - P), min(W, x1 + P), min(H, y1 + P)
    sub = img[b0:b1, a0:a1]
    el = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (k, k))
    clo = np.stack([cv2.morphologyEx(sub[..., c], cv2.MORPH_CLOSE, el) for c in range(3)], -1).astype(np.float32)
    if z.get('flou', 0.8):
        clo = cv2.GaussianBlur(clo, (0, 0), float(z.get('flou', 0.8)))
    lum = cv2.cvtColor(sub, cv2.COLOR_RGB2GRAY).astype(np.float32)
    lc = clo @ np.array([0.299, 0.587, 0.114], np.float32)
    d = lc - lum
    t0, t1 = float(z.get('seuil_bas', 6)), float(z.get('seuil', 22))
    al = np.clip((d - t0) / (t1 - t0), 0, 1)
    zone = np.zeros(lum.shape, bool); zone[y0 - b0:y1 - b0, x0 - a0:x1 - a0] = True
    if 'lum_sil' in z:
        sil = (lum >= z['lum_sil']).astype(np.uint8)
        ks = int(z.get('noyau_sil', k))
        sil = ndimage.binary_fill_holes(cv2.morphologyEx(sil, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (ks, ks))) > 0)
        zone &= sil
    if z.get('y_min') is not None:
        zone[:max(0, z['y_min'] - b0)] = False
    al *= zone
    # coeur rempli à fond : trous de la tache (reflets clairs dans un logo sombre) inclus
    coeur = ndimage.binary_fill_holes(al > 0.5) & zone
    al = np.maximum(al, coeur.astype(np.float32))
    n = int((al > 0.02).sum())
    if not n:
        return img, 0
    out = img.copy()
    o2 = out[b0:b1, a0:a1].astype(np.float32)
    o2 = o2 * (1 - al[..., None]) + clo * al[..., None]
    out[b0:b1, a0:a1] = np.clip(o2 + 0.5, 0, 255).astype(np.uint8)
    return out, n


def profil(img, z, i):
    """Tache sombre posée sur le BORD flou d'une surface claire (écusson au bord d'un bonnet) : la silhouette propre
    (sans l'encoche de la tache) est refaite par fermeture, puis chaque pixel de la tache reçoit la couleur médiane des
    pixels voisins (hors tache) situés à la même distance du bord : le vrai dégradé du bord est reproduit, sans fond tiré
    dedans. Mélange doux selon l'écart avec cette couleur attendue."""
    from scipy import ndimage
    x0, y0, x1, y1 = rect_de(z, i)
    F = int(z.get('fenetre', 10))
    a0, b0, a1, b1 = max(0, x0 - F), max(0, y0 - F), min(W, x1 + F), min(H, y1 + F)
    if z.get('fen_y_max'):
        b1 = min(b1, int(z['fen_y_max']))
    sub = img[b0:b1, a0:a1].astype(np.float32)
    lum = sub @ np.array([0.299, 0.587, 0.114], np.float32)
    k = int(z.get('noyau', 11))
    B = (lum >= z.get('lum_sil', 150)).astype(np.uint8)
    S = ndimage.binary_fill_holes(cv2.morphologyEx(B, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (k, k))) > 0).astype(np.uint8)
    d = cv2.distanceTransform(S, cv2.DIST_L2, 5) - cv2.distanceTransform(1 - S, cv2.DIST_L2, 5)
    dans = np.zeros(lum.shape, bool); dans[y0 - b0:y1 - b0, x0 - a0:x1 - a0] = True
    ech = ~(cv2.dilate(dans.astype(np.uint8), np.ones((3, 3), np.uint8)) > 0)
    pas = float(z.get('pas', 0.5))
    q = np.round(d / pas).astype(int)
    G = sub.copy()
    for v in np.unique(q):
        src = ech & (np.abs(q - v) <= 1)
        if src.sum() < 4:
            continue
        G[q == v] = np.median(sub[src], axis=0)
    # détection : écart avec la fermeture de la luminosité (tache plus petite que le noyau)
    kc = int(z.get('noyau_det', k))
    clo = cv2.morphologyEx(lum, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (kc, kc)))
    t0, t1 = float(z.get('seuil_bas', 5)), float(z.get('seuil', 18))
    al = np.clip((clo - lum - t0) / (t1 - t0), 0, 1) * (dans & (S > 0))
    coeur = ndimage.binary_fill_holes(al > 0.5) & dans & (S > 0)
    al = np.maximum(al, coeur.astype(np.float32))
    bord = (cv2.dilate(coeur.astype(np.uint8), np.ones((3, 3), np.uint8)) > 0) & dans & (S > 0) & ~coeur
    al[bord] = np.maximum(al[bord], 0.5)
    if z.get('flou_alpha'):
        al = np.maximum(al, cv2.GaussianBlur(al, (0, 0), float(z['flou_alpha']))) * (dans & (S > 0))
    # niveau local : gain par couleur mesuré sur un anneau autour de la tache (dans la silhouette)
    m1 = cv2.dilate((al > 0.02).astype(np.uint8), np.ones((3, 3), np.uint8)) > 0
    m3 = cv2.dilate((al > 0.02).astype(np.uint8), cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (11, 11))) > 0
    an = m3 & ~m1 & (S > 0) & (d > 1.0)
    if an.sum() >= 12:
        # écart (image - profil) autour de la tache, approché par un plan (dégradé haut/bas, gauche/droite)
        ys, xs = np.nonzero(an)
        A = np.stack([np.ones_like(xs), xs, ys], 1).astype(np.float32)
        yy, xx = np.mgrid[0:lum.shape[0], 0:lum.shape[1]]
        Af = np.stack([np.ones(xx.size), xx.ravel(), yy.ravel()], 1).astype(np.float32)
        for c in range(3):
            coef, *_ = np.linalg.lstsq(A, sub[an][:, c] - G[an][:, c], rcond=None)
            G[..., c] = np.clip(G[..., c] + (Af @ coef).reshape(lum.shape), 0, 255)
    n = int((al > 0.02).sum())
    if not n:
        return img, 0
    out = img.copy()
    o2 = sub * (1 - al[..., None]) + G * al[..., None]
    out[b0:b1, a0:a1] = np.clip(o2 + 0.5, 0, 255).astype(np.uint8)
    return out, n


def masque(img, z, i):
    x0, y0, x1, y1 = rect_de(z, i)
    m = np.zeros((H, W), np.uint8)
    g = cv2.cvtColor(img, cv2.COLOR_RGB2GRAY).astype(np.int16)
    k = int(z.get('noyau', 7))
    pad = k + 2
    a0, b0, a1, b1 = max(0, x0 - pad), max(0, y0 - pad), min(W, x1 + pad), min(H, y1 + pad)
    sub = g[b0:b1, a0:a1].astype(np.uint8)
    el = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (k, k))
    if z['type'] == 'clair':
        fond = cv2.morphologyEx(sub, cv2.MORPH_OPEN, el)
        d = sub.astype(int) - fond
    else:
        fond = cv2.morphologyEx(sub, cv2.MORPH_CLOSE, el)
        d = fond.astype(int) - sub
    mm = (d > z.get('seuil', 25)).astype(np.uint8)
    full = np.zeros((H, W), np.uint8); full[b0:b1, a0:a1] = mm
    m[y0:y1, x0:x1] = full[y0:y1, x0:x1]
    for r in z.get('fixe', []):
        m[r[1]:r[3], r[0]:r[2]] = 1
    mg = int(z.get('marge', 1))
    if mg and m.any():
        m = cv2.dilate(m, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * mg + 1,) * 2))
    return m


def lire(f):
    p = subprocess.Popen(['ffmpeg', '-v', 'error', '-i', f, '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], stdout=subprocess.PIPE)
    while True:
        b = p.stdout.read(W * H * 3)
        if len(b) < W * H * 3:
            break
        yield np.frombuffer(b, np.uint8).reshape(H, W, 3).copy()


a0, b0 = (0, 10 ** 9)
if o.seulement:
    a0, b0 = map(int, o.seulement.split('-'))
enc = None
if not o.images:
    enc = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', '30',
                            '-i', '-', '-i', o.entree, '-map', '0:v', '-map', '1:a?', '-c:v', 'libx264rgb', '-qp', '0',
                            '-preset', 'ultrafast', '-c:a', 'copy', '-shortest', o.sortie], stdin=subprocess.PIPE)
else:
    os.makedirs(o.images, exist_ok=True)
stats = {}
for i, img in enumerate(lire(o.entree)):
    if o.images and not (a0 <= i <= b0):
        continue
    out = img
    for z in Z:
        a, b = z['images']
        if a <= i <= b and i not in z.get('sauf', []) and z['type'] in ('surface', 'fermeture', 'profil'):
            out, n = {'surface': surface, 'fermeture': fermeture, 'profil': profil}[z['type']](out, z, i)
            if n:
                stats.setdefault(z['nom'], []).append(n)
            continue
        if a <= i <= b and i not in z.get('sauf', []):
            m = masque(img, z, i)
            if m.any():
                bgr = cv2.cvtColor(out, cv2.COLOR_RGB2BGR)
                bgr = cv2.inpaint(bgr, m, int(z.get('rayon', 3)), cv2.INPAINT_TELEA)
                out = cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB)
                stats.setdefault(z['nom'], []).append(int(m.sum()))
    if o.images:
        cv2.imwrite(os.path.join(o.images, '%04d.png' % i), cv2.cvtColor(out, cv2.COLOR_RGB2BGR))
    else:
        enc.stdin.write(out.tobytes())
if enc:
    enc.stdin.close(); enc.wait()
for k, v in stats.items():
    print(k, 'images traitées', len(v), 'pixels max', max(v), 'moyen', int(np.mean(v)))
