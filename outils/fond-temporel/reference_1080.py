"""Reconstitue les dessins à la craie « effacés » sous les anciens sous-titres, directement sur la base 1080 (après l'IA de netteté).
Sous un sous-titre, l'effaceur invente le fond ; si le même endroit est visible SANS sous-titre dans une autre image du même plan
(tableau immobile, même état du dessin), on reprend ce vrai dessin.
Une image de référence m est acceptée pour le rectangle R de l'image n si :
  - R n'est couvert par aucun sous-titre en m, et la main n'y est pas (< 1 %) ;
  - l'anneau autour de R (hors main) est identique entre n et m (moyenne < 3,5, 98e centile < 14) : le dessin n'a pas changé.
On prend la référence la plus proche dans le temps. La main présente en n reste celle de n.
Puis les derniers points sombres (restes des contours des lettres) sont bouchés (points_1080.detecter).
Usage : python3 reference_1080.py <base_1080.mp4> <vmake_zones.json> <sortie.mp4> [--config reglages.json] [--test n1,n2,... --dossier D]
  reglages.json : {"coupes": [débuts des plans..., nombre d'images], "garder": [a, b], "forcer": [[début, fin, x0, x1, réf début, réf fin]]}
  (exemple : exemple_finitions_FB1464.json). Sans coupes, toute la vidéo compte comme un seul plan : à éviter.
  --images a-b : refaire seulement ces images (le cache des bandes <dossier de la base>/bandes_1080.npy est réutilisé s'il existe : l'effacer si la base a changé dans la bande).
  --plage a-b : sortir seulement les images a à b-1, pour calculer en 3 morceaux en même temps ; construire d'abord le cache
  (un --test sur une image), sinon les 3 morceaux le construisent ensemble."""
import json, os, subprocess, sys, argparse
import numpy as np
from scipy import ndimage as nd
from PIL import Image
sys.argv_sauve = sys.argv
from points_1080 import detecter, remplir

Y0, Y1 = 1275, 1464; HB = Y1 - Y0; W, H = 1080, 1920
COUPES = [0, 10 ** 7]
GARDER = (-1, -1)   # images à ne pas toucher (ex. un objet qui glisse)
PORTEE = 240


def main_bras(b):
    """main / manche sur la bande 1080 (repérage en 720 comme fond_temporel)"""
    p = np.array(Image.fromarray(b).resize((720, 126), Image.BILINEAR)).astype(np.int16)
    R, G, B = p[..., 0], p[..., 1], p[..., 2]; moy = p.mean(-1)
    peau = (R - G > 25) & (G - B > 8) & (R - B > 45) & (R > 110)
    manche = (p.max(-1) < 70) & ((p.max(-1) - p.min(-1)) < 15) & (np.abs(G - R) < 12)
    m = peau | manche; lab, k = nd.label(m)
    if k:
        t = nd.sum(m, lab, range(1, k + 1)); m = np.isin(lab, np.nonzero(t >= 300)[0] + 1)
    sombre = moy < 0.55 * np.median(moy); lab, k = nd.label(sombre)
    if k:
        t = nd.sum(sombre, lab, range(1, k + 1)); m |= np.isin(lab, np.nonzero(t >= 1500)[0] + 1)
    m = nd.binary_dilation(m, iterations=6)
    return np.array(Image.fromarray(m.astype(np.uint8) * 255).resize((W, HB), Image.NEAREST)) > 0


def rect_1080(r, marge):
    x0, y0, x1, y1 = [int(round(v * 1.5)) for v in r]
    return max(0, x0 - marge), max(0, y0 - Y0 - marge), min(W, x1 + marge), min(HB, y1 - Y0 + marge)


def masque(rs, marge):
    m = np.zeros((HB, W), bool)
    for r in rs:
        x0, y0, x1, y1 = rect_1080(r, marge)
        if y1 > y0: m[y0:y1, x0:x1] = True
    return m


def plan_de(n):
    for s, e in zip(COUPES[:-1], COUPES[1:]):
        if s <= n < e: return s, e
    return n, n + 1


class Bandes:
    def __init__(s, base, cache):
        s.cache = cache
        if not os.path.exists(cache + '.ok'):
            mm = np.lib.format.open_memmap(cache, mode='w+', dtype=np.uint8, shape=(4988, HB, W, 3))
            l = subprocess.Popen(['ffmpeg', '-v', 'error', '-i', base, '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], stdout=subprocess.PIPE)
            n = 0
            while True:
                x = l.stdout.read(W * H * 3)
                if len(x) < W * H * 3: break
                mm[n] = np.frombuffer(x, np.uint8).reshape(H, W, 3)[Y0:Y1]; n += 1
            mm.flush(); del mm; open(cache + '.ok', 'w').write(str(n))
        s.b = np.load(cache, mmap_mode='r'); s.mains = {}

    def main(s, n):
        if n not in s.mains:
            if len(s.mains) > 600: s.mains.clear()
            s.mains[n] = main_bras(np.ascontiguousarray(s.b[n]))
        return s.mains[n]


LUMS = {}
def lum_de(B, m):
    if m not in LUMS:
        if len(LUMS) > 400: LUMS.clear()
        LUMS[m] = nd.gaussian_filter(np.asarray(B.b[m], np.float32).mean(-1), 1.2)
    return LUMS[m]


# cas où le contrôle est impossible (l'effaceur a bavé sur tout le dessin autour du sous-titre) :
# (image début, image fin, x0, x1 en px 1080, première et dernière image de référence) — vérifié à l'œil sur la source
FORCER = []
BANDE = 48   # largeur des bandes verticales (px 1080) : chaque bande vient de l'image la plus proche, recalée (la caméra zoome lentement)
DMAX = 14    # décalage maximal cherché (px)


def decalage(A_, B_, a):
    """décalage entier (dy, dx) tel que B_ décalé ressemble à A_ sur le masque a (corrélation de phase)"""
    ma = a.astype(np.float32); A0 = (A_ - (A_ * ma).sum() / ma.sum()) * ma; B0 = (B_ - (B_ * ma).sum() / ma.sum()) * ma
    F = np.fft.fft2(A0) * np.conj(np.fft.fft2(B0)); F /= np.maximum(np.abs(F), 1e-6)
    c = np.real(np.fft.ifft2(F)); hh, ww = c.shape
    c = np.roll(np.roll(c, DMAX, 0), DMAX, 1)[:2 * DMAX + 1, :2 * DMAX + 1]
    dy, dx = np.unravel_index(np.argmax(c), c.shape)
    return dy - DMAX, dx - DMAX


def decale(x, dy, dx):
    return np.roll(np.roll(x, dy, 0), dx, 1)


def corriger(n, B, zones):
    rs = zones.get(n) or []
    cur = np.ascontiguousarray(B.b[n]).copy()
    if not rs or GARDER[0] <= n <= GARDER[1]: return cur, 0, []
    s, e = plan_de(n); mn = B.main(n); Ln = lum_de(B, n); zn = masque(rs, 10); zc = masque(rs, 30)  # l'effaceur a pu baver autour du sous-titre
    num = np.zeros((HB, W, 3), np.float32); den = np.zeros((HB, W), np.float32); faits = []
    libres = {}
    for r in rs:
        x0, y0, x1, y1 = rect_1080(r, 10)
        if y1 <= y0: continue
        for sx in range(x0, x1, BANDE):
            sx1 = min(x1, sx + BANDE); ex0, ex1 = max(0, sx - 20), min(W, sx1 + 20)
            if mn[y0:y1, sx:sx1].mean() > 0.6: continue
            # fenêtre de contrôle autour de la bande
            wx0, wx1 = max(0, sx - 70), min(W, sx1 + 70)
            trouve = None
            for d in range(1, PORTEE):
                for m in (n + d, n - d):
                    if not (s <= m < e) or GARDER[0] <= m <= GARDER[1]: continue
                    zm = masque(zones.get(m) or [], 10)
                    if zm[y0:y1, ex0:ex1].any(): continue
                    mm = B.main(m)
                    if mm[y0:y1, ex0:ex1].mean() > 0.01: continue
                    a = ~zc & ~mn & ~zm & ~mm; a = a[:, wx0:wx1]
                    if a.sum() < 2500: continue
                    Lm = lum_de(B, m)
                    dy, dx = decalage(Ln[:, wx0:wx1], Lm[:, wx0:wx1], a)
                    Lmd = decale(Lm, dy, dx)[:, wx0:wx1]
                    a2 = a.copy(); a2[:3] = a2[-3:] = False
                    D = np.abs(Ln[:, wx0:wx1] - Lmd)[a2]
                    if D.size > 2000 and D.mean() < 3.5 and np.percentile(D, 98) < 16: trouve = (m, dy, dx); break
                if trouve is not None or d > 120: break
            if trouve is None:
                for f0, f1, fx0, fx1, r0, r1 in FORCER:
                    if f0 <= n <= f1 and fx0 <= sx < fx1:
                        for m in range(r0, r1 + 1):
                            zm = masque(zones.get(m) or [], 10); mm = B.main(m)
                            if zm[y0:y1, ex0:ex1].any() or mm[y0:y1, ex0:ex1].mean() > 0.3: continue
                            a = (~zc & ~mn & ~zm & ~mm)[:, wx0:wx1]; Lm = lum_de(B, m)
                            dy, dx = decalage(Ln[:, wx0:wx1], Lm[:, wx0:wx1], a)
                            if np.abs(Ln[:, wx0:wx1] - decale(Lm, dy, dx)[:, wx0:wx1])[a].mean() < 12: trouve = (m, dy, dx); break
            if trouve is None: continue
            m, dy, dx = trouve
            w = np.zeros((HB, W), np.float32); w[y0:y1, sx:sx1] = 1; w = nd.gaussian_filter(w, 6)
            num += decale(np.asarray(B.b[m], np.float32), dy, dx) * w[..., None]; den += w; faits.append((int(m), int(dy), int(dx)))
    if faits:
        cible = np.zeros((HB, W), np.float32)
        for r in rs:
            x0, y0, x1, y1 = rect_1080(r, 10)
            if y1 > y0: cible[y0:y1, x0:x1] = 1
        a = nd.gaussian_filter(cible, 3) * np.clip(den / 0.5, 0, 1) * (1 - nd.gaussian_filter(mn.astype(np.float32), 2))
        ref = num / np.maximum(den, 1e-3)[..., None]
        cur = np.clip(cur * (1 - a[..., None]) + ref * a[..., None], 0, 255).astype(np.uint8)
    p = detecter(cur, rs)
    if p.any(): cur = remplir(cur, p, 6)
    return cur, int(p.sum()), sorted(set(faits))


if __name__ == '__main__':
    ap = argparse.ArgumentParser(); ap.add_argument('base'); ap.add_argument('zones'); ap.add_argument('sortie')
    ap.add_argument('--test'); ap.add_argument('--dossier', default='.'); ap.add_argument('--config')
    ap.add_argument('--images', help='a-b : ne traiter que ces images (les autres passent telles quelles)')
    ap.add_argument('--plage', help='a-b : ne SORTIR que ces images (calcul en morceaux, à recoller ensuite)'); A = ap.parse_args()
    I0, I1 = (int(v) for v in A.images.split('-')) if A.images else (0, 10 ** 7)
    if A.config:
        RG = json.load(open(A.config))
        COUPES[:] = RG.get('coupes', COUPES); FORCER[:] = [tuple(f) for f in RG.get('forcer', [])]
        if 'garder' in RG: GARDER = tuple(RG['garder'])
    zones = {int(k): v for k, v in json.load(open(A.zones))['zones'].items()}
    B = Bandes(A.base, os.path.join(os.path.dirname(os.path.abspath(A.base)), 'bandes_1080.npy'))
    if A.test:
        for n in [int(v) for v in A.test.split(',')]:
            out, px, faits = corriger(n, B, zones)
            Image.fromarray(np.vstack([np.asarray(B.b[n]), out])).save(f'{A.dossier}/r{n}.png')
            print(n, 'références', faits, 'points', px)
        sys.exit()
    Q0, Q1 = (int(v) for v in A.plage.split('-')) if A.plage else (0, 10 ** 7)
    selq = ['-vf', f"select='between(n\\,{Q0}\\,{Q1 - 1})'", '-fps_mode', 'passthrough'] if A.plage else []
    lb = subprocess.Popen(['ffmpeg', '-v', 'error', '-i', A.base] + selq + ['-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], stdout=subprocess.PIPE)
    ec = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', '24', '-i', '-',
                          '-c:v', 'libx264', '-qp', '0', '-preset', 'ultrafast', '-pix_fmt', 'yuv444p', A.sortie], stdin=subprocess.PIPE)
    n = Q0; nref = 0; npts = 0; journal = []
    while True:
        x = lb.stdout.read(W * H * 3)
        if len(x) < W * H * 3: break
        if zones.get(n) and I0 <= n <= I1:
            out, px, faits = corriger(n, B, zones)
            fr = np.frombuffer(x, np.uint8).reshape(H, W, 3).copy(); fr[Y0:Y1] = out; x = fr.tobytes()
            nref += len(faits); npts += px; journal.append([n, faits, px])
        ec.stdin.write(x); n += 1
    ec.stdin.close(); ec.wait()
    json.dump(journal, open(A.sortie + '.journal.json', 'w'))
    print(f'{n} images, {nref} rectangles repris d\'une autre image du plan, {npts} pixels de points bouchés')
