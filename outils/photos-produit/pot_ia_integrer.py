#!/usr/bin/env python3
"""Plan refait par une IA vidéo (Kie / Higgsfield, 24 i/s) : on ne garde QUE le produit refait, posé sur notre image.

usage : pot_ia_integrer.py entree_30ips.mp4 ia.mp4 sortie.mp4 --zone x0,y0,x1,y1 [--decalage auto|<s>] [--seuil 26]
                           [--controle dossier]
- entree : notre segment (visage, lèvres françaises, netteté IA) tel qu'envoyé à l'IA ; sortie : même nombre d'images, 30 i/s
- zone : rectangle où le produit peut se trouver pendant tout le plan (le reste de l'image n'est jamais touché)
- decalage : avance de la vidéo IA sur la nôtre en secondes ; « auto » mesure l'avance ET la vitesse (temps IA = v x t + avance ;
  Kling 3.0 Omni : avance environ +0,067 s, durée rendue jusqu'à 2,5 % plus courte ou plus longue que l'entrée)
Étapes : 1) décalage dans le temps mesuré hors zone ; 2) couleurs IA calées sur les nôtres (droite par canal, hors zone) ;
3) 24 -> 30 i/s par flux optique ; 4) masque = ce que l'IA a changé dans la zone (le produit, nouveau et ancien),
fermé, rempli, élargi puis lissé dans le temps ; 5) fondu doux du produit IA dans notre image. Sortie sans perte.
"""
import subprocess, sys, os, argparse, numpy as np, cv2

p = argparse.ArgumentParser()
p.add_argument('entree'); p.add_argument('ia'); p.add_argument('sortie')
p.add_argument('--zone', required=True); p.add_argument('--decalage', default='auto')
p.add_argument('--seuil', type=float, default=26); p.add_argument('--elargir', type=int, default=10)
p.add_argument('--controle', default='')
p.add_argument('--rose', action='store_true', help='ajouter la forme entière du pot à étiquette rose')
p.add_argument('--haut', type=float, default=0.55); p.add_argument('--bas', type=float, default=0.2)
A = p.parse_args()
x0, y0, x1, y1 = map(int, A.zone.split(','))


def rd(f):
    s = subprocess.run(['ffprobe', '-v', 'error', '-select_streams', 'v', '-show_entries', 'stream=width,height,r_frame_rate',
                        '-of', 'csv=p=0', f], capture_output=True, text=True).stdout.strip().split(',')
    w, h = int(s[0]), int(s[1]); n, d = s[2].split('/')
    raw = subprocess.run(['ffmpeg', '-nostdin', '-v', 'error', '-i', f, '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-'],
                         capture_output=True).stdout
    return np.frombuffer(raw, np.uint8).reshape(-1, h, w, 3), float(n) / float(d)


E, fe = rd(A.entree); H, fh = rd(A.ia)
if H.shape[1:3] != E.shape[1:3]:
    H = np.stack([cv2.resize(h, (E.shape[2], E.shape[1]), interpolation=cv2.INTER_CUBIC) for h in H])
n = len(E); hgt, wid = E.shape[1:3]
print(f'entrée {n} images à {fe:g} i/s, IA {len(H)} images à {fh:g} i/s')
hors = np.ones((hgt, wid), bool); hors[y0:y1, x0:x1] = False

# 1) décalage dans le temps : comparaison en petit, hors zone
pe = np.stack([cv2.resize(cv2.cvtColor(e, cv2.COLOR_BGR2GRAY), (wid // 8, hgt // 8), interpolation=cv2.INTER_AREA) for e in E]).astype(np.float32)
ph = np.stack([cv2.resize(cv2.cvtColor(h, cv2.COLOR_BGR2GRAY), (wid // 8, hgt // 8), interpolation=cv2.INTER_AREA) for h in H]).astype(np.float32)
hp = cv2.resize(hors.astype(np.uint8), (wid // 8, hgt // 8), interpolation=cv2.INTER_NEAREST).astype(bool)


def ecart(o, sc=1.0, js=None):
    s = []
    for j in (js if js is not None else range(2, n - 2, 2)):
        q = (sc * j / fe + o) * fh; k = int(np.floor(q)); a = q - k
        if k < 0 or k + 1 >= len(ph): continue
        g = (1 - a) * ph[k] + a * ph[k + 1]
        s.append(np.abs(g - pe[j])[hp].mean())
    return np.mean(s) if len(s) > 0.5 * len(range(2, n - 2, 2) if js is None else js) else 1e9


# temps IA = sc * t + o : l'IA peut rendre un plan un peu plus court ou plus long que l'entrée (Kling : jusqu'à 2,5 %)
sc = 1.0
if A.decalage == 'auto':
    best = (1e9, 0.0, 1.0)
    for s_ in np.arange(0.95, 1.0501, 0.005):
        for o_ in np.arange(-0.3, 0.3001, 1 / 60):
            e_ = ecart(o_, s_, range(2, n - 2, 6))
            if e_ < best[0]: best = (e_, o_, s_)
    _, o, sc = best
    best = (1e9, o, sc)
    for s_ in np.arange(sc - 0.005, sc + 0.00501, 0.001):
        for o_ in np.arange(o - 1 / 60, o + 1 / 60 + 1e-6, 1 / 240):
            e_ = ecart(o_, s_)
            if e_ < best[0]: best = (e_, o_, s_)
    e0, o, sc = best; o, sc = float(o), float(sc)
    print(f'temps IA = {sc:.4f} x t {o:+.3f} s (écart {e0:.2f}, sans recalage {ecart(0.0):.2f})')
    q4 = np.array_split(np.arange(2, n - 2), 4)
    for part in q4:  # contrôle : reste-t-il un décalage local ?
        loc = min(np.arange(-0.1, 0.1001, 1 / 120), key=lambda d: ecart(o + d, sc, part))
        print(f'  images {part[0]}-{part[-1]} : reste {loc * 30:+.1f} image(s)')
else:
    o = float(A.decalage)

# 2) couleurs : droite a + b.x par canal, hors zone, sur images floutées au même instant
xs = [[], [], []]; ys = [[], [], []]
for j in range(0, n, 3):
    k = int(round((sc * j / fe + o) * fh))
    if not 0 <= k < len(H): continue
    a = cv2.GaussianBlur(E[j], (0, 0), 6)[::8, ::8]; b = cv2.GaussianBlur(H[k], (0, 0), 6)[::8, ::8]
    ok = (np.abs(a.astype(int) - b.astype(int)).max(-1) < 25) & hors[::8, ::8]
    for c in range(3):
        xs[c].append(b[..., c][ok]); ys[c].append(a[..., c][ok])
lut = np.zeros((3, 256), np.uint8)
for c in range(3):
    x = np.concatenate(xs[c]).astype(np.float64); y = np.concatenate(ys[c]).astype(np.float64)
    bb, aa = np.polyfit(x, y, 1); bb = float(np.clip(bb, 0.94, 1.06)); aa = float(np.mean(y - bb * x))
    lut[c] = np.clip(aa + bb * np.arange(256), 0, 255).round().astype(np.uint8)
    print(f'canal {"BGR"[c]} : y = {aa:.2f} + {bb:.4f} x')

# 3) image IA à l'instant de chaque image de sortie (flux optique, seulement dans la zone élargie)
m = 40; zx0, zy0, zx1, zy1 = max(0, x0 - m), max(0, y0 - m), min(wid, x1 + m), min(hgt, y1 + m)
Hz = np.stack([np.stack([cv2.LUT(h[zy0:zy1, zx0:zx1, c], lut[c]) for c in range(3)], -1) for h in H])
dis = cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_MEDIUM)
gx, gy = np.meshgrid(np.arange(zx1 - zx0, dtype=np.float32), np.arange(zy1 - zy0, dtype=np.float32))
cache = {}


def flows(k):
    if k not in cache:
        a = cv2.cvtColor(Hz[k], cv2.COLOR_BGR2GRAY); b = cv2.cvtColor(Hz[k + 1], cv2.COLOR_BGR2GRAY)
        cache[k] = (dis.calc(a, b, None), dis.calc(b, a, None))
    return cache[k]


def ia_a(j):
    q = (sc * j / fe + o) * fh
    q = min(max(q, 0.0), len(Hz) - 1.0); k = int(np.floor(q)); a = float(q - k)
    if k >= len(Hz) - 1 or a < 1e-3: return Hz[k].copy()
    f01, f10 = flows(k)
    w0 = cv2.remap(Hz[k], gx + a * f10[..., 0], gy + a * f10[..., 1], cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
    w1 = cv2.remap(Hz[k + 1], gx + (1 - a) * f01[..., 0], gy + (1 - a) * f01[..., 1], cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
    return cv2.addWeighted(w0, 1 - a, w1, a, 0)


# images hors de la vidéo IA (elle finit un peu avant notre plan, ou commence après) : le dernier produit IA
# est déplacé avec le mouvement de NOTRE image (flux optique), au lieu de rester figé
couvert = [0 <= (sc * j / fe + o) * fh <= len(Hz) - 1 for j in range(n)]
jok = [j for j in range(n) if couvert[j]]
if len(jok) < n: print(f'{n - len(jok)} image(s) hors de la vidéo IA : produit suivi avec le mouvement de notre image')


def gz(j): return cv2.cvtColor(E[j, zy0:zy1, zx0:zx1], cv2.COLOR_BGR2GRAY)


K = [None] * n
for j in jok: K[j] = ia_a(j)
for j in range(n):
    if K[j] is None:
        jr = min(jok, key=lambda x: abs(x - j))
        fl = dis.calc(gz(j), gz(jr), None)  # pour chaque pixel de l'image j, où il était dans l'image jr
        K[j] = cv2.remap(K[jr], gx + fl[..., 0], gy + fl[..., 1], cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)

# 4) masques : ce qui a changé dans la zone (le produit), un seul bloc par image
def forme_pot(im):
    """Pot à étiquette rose : rectangle tourné du rose vif (pas le bordeaux du pull ni la peau), prolongé vers le haut
    (épaule + bouchon blanc, --haut x hauteur du rose) et vers le bas (bas blanc du pot, --bas)."""
    b_, g_, r_ = [im[..., i].astype(np.int16) for i in range(3)]
    rose = ((r_ - g_ > 70) & (r_ > 150) & (b_ > g_ + 10)).astype(np.uint8)
    rose = cv2.morphologyEx(rose, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (15, 15)))
    nb, lab, st, _ = cv2.connectedComponentsWithStats(rose)
    out = np.zeros(im.shape[:2], np.uint8)
    if nb < 2: return out
    i = 1 + int(np.argmax(st[1:, cv2.CC_STAT_AREA]))
    if st[i, cv2.CC_STAT_AREA] < 800: return out
    ys, xs = np.nonzero(lab == i)
    (cx, cy), (w_, h_), ang = cv2.minAreaRect(np.stack([xs, ys], 1).astype(np.float32))
    if w_ > h_: w_, h_, ang = h_, w_, ang - 90  # le grand côté est la hauteur du pot
    t = np.deg2rad(ang); ux, uy = -np.sin(t), np.cos(t)  # axe du pot, vers le bas
    cx += ux * h_ * (A.bas - A.haut) / 2; cy += uy * h_ * (A.bas - A.haut) / 2
    box = cv2.boxPoints(((cx, cy), (w_ * 1.08, h_ * (1 + A.haut + A.bas)), ang)).astype(np.int32)
    cv2.fillPoly(out, [box], 1)
    return out


dedans = np.zeros((zy1 - zy0, zx1 - zx0), np.uint8); dedans[y0 - zy0:y1 - zy0, x0 - zx0:x1 - zx0] = 1
ker = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (31, 31)); kop = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (9, 9)); kel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * A.elargir + 1,) * 2)
M = []
for j in range(n):
    d = np.abs(cv2.GaussianBlur(E[j, zy0:zy1, zx0:zx1], (0, 0), 2).astype(np.int16) - cv2.GaussianBlur(K[j], (0, 0), 2).astype(np.int16)).max(-1)
    b = ((d > A.seuil) & (dedans > 0)).astype(np.uint8)
    b = cv2.morphologyEx(b, cv2.MORPH_OPEN, kop)  # motifs fins du pull qui ont bougé : écartés
    b = cv2.morphologyEx(b, cv2.MORPH_CLOSE, ker)
    nb, lab, st, _ = cv2.connectedComponentsWithStats(b)
    if nb > 1:
        gros = 1 + int(np.argmax(st[1:, cv2.CC_STAT_AREA])); aire = st[gros, cv2.CC_STAT_AREA]
        b = np.isin(lab, [i for i in range(1, nb) if st[i, cv2.CC_STAT_AREA] > 0.15 * aire]).astype(np.uint8)
    if A.rose:  # forme entière du pot (ancien et nouveau) : si les deux pots se ressemblent, l'écart seul n'en voit qu'une partie
        for im in (E[j, zy0:zy1, zx0:zx1], K[j]):
            b = np.maximum(b, forme_pot(im) * dedans)
    cs, _ = cv2.findContours(b, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    b = np.zeros_like(b); cv2.drawContours(b, cs, -1, 1, -1)  # trous remplis (texte de l'étiquette identique par endroits)
    M.append(cv2.dilate(b, kel).astype(np.float32))
M = np.stack(M)
Ml = np.stack([M[max(0, j - 2):j + 3].max(0) for j in range(n)])  # pas de bord qui tremble d'une image à l'autre
Ml = np.stack([cv2.GaussianBlur(mm, (0, 0), 4) * dedans for mm in Ml])
print('aire moyenne du masque :', int(M.sum((1, 2)).mean()), 'px')

# 5) fondu et écriture
pr = subprocess.Popen(['ffmpeg', '-nostdin', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-s', f'{wid}x{hgt}', '-r', '30',
                       '-i', '-', '-c:v', 'libx264', '-qp', '0', '-preset', 'ultrafast', '-pix_fmt', 'yuv444p', '-r', '30', A.sortie],
                      stdin=subprocess.PIPE)
if A.controle: os.makedirs(A.controle, exist_ok=True)
for j in range(n):
    img = E[j].copy(); w = Ml[j][..., None]
    img[zy0:zy1, zx0:zx1] = np.clip(E[j, zy0:zy1, zx0:zx1] * (1 - w) + K[j] * w + 0.5, 0, 255).astype(np.uint8)
    pr.stdin.write(np.ascontiguousarray(img).tobytes())
    if A.controle and j % 30 == 0:
        v = img[zy0:zy1, zx0:zx1].copy(); c = (Ml[j] > 0.5).astype(np.uint8)
        cs, _ = cv2.findContours(c, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE); cv2.drawContours(v, cs, -1, (0, 255, 0), 1)
        cv2.imwrite(f'{A.controle}/masque_{j:04d}.png', np.hstack([E[j, zy0:zy1, zx0:zx1], v]))
pr.stdin.close(); pr.wait()
print('ok', A.sortie)
