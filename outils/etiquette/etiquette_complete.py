"""Pose l'étiquette COMPLÈTE (bande du bas comprise : « 60 gélules », « 100 % Végane ») de la photo de l'élève
sur le flacon de la vidéo 1080, à la place de l'étiquette d'origine.
Géométrie : les rectangles 720 de craie_flacon_etiquette.json (x1,5). Rangées mesurées sur la vidéo (FB1464) :
haut du rose = haut du rect + 0,022 h ; fin du rose = + 0,983 h ; la bande blanche suit, tassée à 0,85 (elle est
plus courte sur le flacon d'origine), puis le bas du flacon reste visible.
Usage : python3 etiquette_complete.py <entree.mp4> <sortie.mp4> [--test 4300,4600 --dossier D]"""
import argparse, json, subprocess, numpy as np
from PIL import Image
import scipy.ndimage as nd
P = argparse.ArgumentParser(); P.add_argument('entree'); P.add_argument('sortie')
P.add_argument('--photo', required=True, help='photo du produit de l élève, étiquette de face')
P.add_argument('--config', default='craie_flacon_etiquette.json'); P.add_argument('--test', default=''); P.add_argument('--dossier', default='/tmp')
A = P.parse_args()
W, H, K = 1080, 1920, 1.5
# photo : colonnes de l'étiquette, haut du rose, fin du rose (début de la bande blanche), bas de l'étiquette
PX0, PX1, PTOP, PBANDE, PBAS = 229, 853, 444, 1055, 1228   # mesurés sur la photo Betalia 1092x1441 (profil de lumière au centre) : à remesurer pour une autre photo
TOP, BANDE, TASSE = 0.022, 0.983, 0.85
photo = np.array(Image.open(A.photo).convert('RGB'), np.float32)
haut_p, bande_p = photo[PTOP:PBANDE, PX0:PX1], photo[PBANDE:PBAS, PX0:PX1]
FIN = BANDE + (PBAS - PBANDE) / (PBANDE - PTOP) * (BANDE - TOP) * TASSE
plans = json.load(open(A.config))['etiquette']['plans']


def rose(f):
    R, G, B = f[..., 0], f[..., 1], f[..., 2]
    return (R > 135) & (R - G > 55) & (B > 50) & (B < R)


def rects(n):
    out = []
    for pl in plans:
        if pl['images'][0] <= n <= pl['images'][1]:
            if 'hauts' in pl:
                t = pl['hauts'][n - pl['images'][0]]; out.append([pl['x'][0], t, pl['x'][1], t + pl['hauteur']])
            else:
                out.append(pl['rect'])
    return [[round(v * K) for v in r] for r in out]


def profil(f, m):
    lum = f.mean(-1)
    p = np.array([np.median(lum[:, j][m[:, j]]) if m[:, j].sum() > 3 else np.nan for j in range(f.shape[1])])
    ok = ~np.isnan(p)
    if ok.sum() < 5: return np.ones(f.shape[1])
    p = np.interp(np.arange(len(p)), np.nonzero(ok)[0], p[ok]); p = nd.gaussian_filter1d(p, max(2, len(p) / 25))
    return p / np.percentile(p, 90)


def appliquer(n, img):
    for (x0, y0, x1, y1) in rects(n):
        h = y1 - y0; ya, yb, yf = y0 + round(TOP * h), y0 + round(BANDE * h), y0 + round(FIN * h)
        ww = x1 - x0
        lab = np.concatenate([np.array(Image.fromarray(haut_p.astype(np.uint8)).resize((ww, yb - ya), Image.LANCZOS), np.float32),
                              np.array(Image.fromarray(bande_p.astype(np.uint8)).resize((ww, yf - yb), Image.LANCZOS), np.float32)])
        ca, cb = max(0, ya), min(H, yf)
        if cb - ca < 6: continue
        lab = lab[ca - ya:cb - ya]; reg = img[ca:cb, x0:x1]
        R, G, B = reg[..., 0], reg[..., 1], reg[..., 2]
        rv = rose(reg)
        if rv.sum() < 40: continue
        tableau = (G >= R - 5) & (reg.max(-1) < 120)
        peau = (R - G > 25) & (G - B > 8) & (R - B > 45) & (G > 95)
        manche = (reg.max(-1) < 45) & ((reg.max(-1) - reg.min(-1)) < 14)
        excl = tableau | peau | manche
        lb, nb = nd.label(excl)
        if nb:  # seulement les grandes taches (main, manche, tableau) : les petits points dans les lettres sont des faux
            tailles = nd.sum(excl, lb, range(1, nb + 1)); excl = np.isin(lb, 1 + np.nonzero(tailles >= 150)[0])
        zone = ~nd.binary_dilation(excl, iterations=2)
        zone = nd.binary_opening(zone, iterations=2)
        # couleurs : gain du rose et gain du blanc calés sur la vidéo, ombrage du cylindre par colonnes
        rl = rose(lab); bl = (lab.min(-1) > 190); bv = (reg.min(-1) > 170) & ~peau
        g_rose = np.clip(reg[rv].mean(0) / np.maximum(lab[rl].mean(0), 1), 0.6, 1.5) if rl.sum() > 50 else np.ones(3)
        g_blanc = np.clip(reg[bv].mean(0) / np.maximum(lab[bl].mean(0), 1), 0.75, 1.1) if (bv.sum() > 50 and bl.sum() > 50) else np.full(3, 0.93)
        wr = nd.gaussian_filter(rl.astype(np.float32), 1.0)[..., None]
        ratio = np.clip(profil(reg, rv) / np.maximum(profil(lab, rl), 0.2), 0.55, 1.15)
        lab = lab * (wr * g_rose + (1 - wr) * g_blanc) * ratio[None, :, None]
        a = nd.gaussian_filter(zone.astype(np.float32), 0.8)[..., None]
        reg[:] = reg * (1 - a) + np.clip(lab, 0, 255) * a


tests = [int(v) for v in A.test.split(',') if v]
if tests:
    for n in tests:
        raw = subprocess.run(['ffmpeg', '-v', 'error', '-ss', str(n / 24), '-i', A.entree, '-frames:v', '1', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], capture_output=True).stdout
        img = np.frombuffer(raw, np.uint8).reshape(H, W, 3).astype(np.float32); avant = img.copy(); appliquer(n, img)
        Image.fromarray(np.concatenate([avant, img], 1).astype(np.uint8)).save(f'{A.dossier}/eti_{n}.png')
    raise SystemExit
lect = subprocess.Popen(['ffmpeg', '-v', 'error', '-i', A.entree, '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], stdout=subprocess.PIPE)
ecr = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', '24', '-i', '-',
                        '-c:v', 'libx264', '-qp', '0', '-preset', 'ultrafast', '-pix_fmt', 'yuv444p', A.sortie], stdin=subprocess.PIPE)
n = faites = 0
while len(buf := lect.stdout.read(W * H * 3)) == W * H * 3:
    if rects(n):
        img = np.frombuffer(buf, np.uint8).reshape(H, W, 3).astype(np.float32); appliquer(n, img)
        buf = np.clip(img + 0.5, 0, 255).astype(np.uint8).tobytes(); faites += 1
    ecr.stdin.write(buf); n += 1
ecr.stdin.close(); ecr.wait(); print(f'{A.sortie} : {n} images, {faites} avec la nouvelle étiquette')
