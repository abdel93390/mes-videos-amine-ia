"""Prépare l'ENTRÉE de l'IA de netteté : la source (avec les mots traduits) partout, et la vidéo nettoyée seulement là où il y avait
un sous-titre d'origine (rectangles des zones + marge), avec un fondu dans l'espace ET dans le temps (±6 images) pour ne pas « sauter »
quand un sous-titre apparaît ou disparaît. Évite les carrés de compression de l'effaceur sur tout le tableau.
Usage : python3 composer_ia.py <src_720.mp4> <nettoyee_720.mp4> <vmake_zones.json> <sortie.mp4> [--test n1,n2 --dossier D]
Sortie sans perte (x264 qp 0)."""
import json, subprocess, sys, argparse
import numpy as np
from scipy import ndimage as nd
from PIL import Image
ap = argparse.ArgumentParser(); ap.add_argument('src'); ap.add_argument('net'); ap.add_argument('zones'); ap.add_argument('sortie')
ap.add_argument('--test'); ap.add_argument('--dossier', default='.'); ap.add_argument('--marge', type=int, default=16); ap.add_argument('--bande', default='840,990', help='y0,y1 (720) de la bande des sous-titres'); A = ap.parse_args()
A.bande = [int(v) for v in A.bande.split(',')]
W, H = 720, 1280; T = 6
Z = {int(k): v for k, v in json.load(open(A.zones))['zones'].items()}


def masque_zone(n):
    m = np.zeros((H, W), bool)
    for x0, y0, x1, y1 in Z.get(n, []):
        if y1 < A.bande[0] or y0 > A.bande[1]: continue   # hors de la bande des sous-titres : fausse détection de l'effaceur (dessin), on garde la source
        m[max(0, y0 - A.marge):y1 + A.marge, max(0, x0 - A.marge):x1 + A.marge] = True
    return m


def alpha(n):
    a = np.zeros((H, W), np.float32)
    for k in range(-T, T + 1):
        if Z.get(n + k): a = np.maximum(a, masque_zone(n + k) * (1 - abs(k) / (T + 1)))
    return nd.gaussian_filter(a, 4) if a.any() else a


def melange(s, c, n):
    a = alpha(n)
    if not a.any(): return s
    return np.clip(s.astype(np.float32) * (1 - a[..., None]) + c.astype(np.float32) * a[..., None] + 0.5, 0, 255).astype(np.uint8)


def lire(v, n):
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', v, '-vf', f"select='eq(n\\,{n})'", '-frames:v', '1', '-fps_mode', 'passthrough',
                          '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], capture_output=True).stdout
    return np.frombuffer(raw, np.uint8).reshape(H, W, 3)


if A.test:
    for n in [int(v) for v in A.test.split(',')]:
        s, c = lire(A.src, n), lire(A.net, n); o = melange(s, c, n)
        Image.fromarray(np.hstack([s, c, o])).save(f'{A.dossier}/c{n}.png'); print(n)
    sys.exit()
ls = subprocess.Popen(['ffmpeg', '-v', 'error', '-i', A.src, '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], stdout=subprocess.PIPE)
lc = subprocess.Popen(['ffmpeg', '-v', 'error', '-i', A.net, '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], stdout=subprocess.PIPE)
ec = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', '24', '-i', '-',
                      '-c:v', 'libx264', '-qp', '0', '-preset', 'ultrafast', '-pix_fmt', 'yuv444p', A.sortie], stdin=subprocess.PIPE)
n = 0; S = W * H * 3
while True:
    s = ls.stdout.read(S); c = lc.stdout.read(S)
    if len(s) < S or len(c) < S: break
    ec.stdin.write(melange(np.frombuffer(s, np.uint8).reshape(H, W, 3), np.frombuffer(c, np.uint8).reshape(H, W, 3), n).tobytes()); n += 1
ec.stdin.close(); ec.wait(); print(f'{A.sortie} : {n} images')
