"""Zones réellement effacées, image par image : compare la vidéo d'origine et la sortie de l'effaceur dans une bande,
et écrit {image: [x0, y0, x1, y1]} (rectangle des pixels changés), à l'échelle voulue (ex. 1.5 pour passer de 720 à 1080).
Sert au fond sombre des sous-titres (outils/rendu-1080/karaoke_fond_sombre.py --zones) : il couvre exactement l'ancien texte.
Usage : python3 zones_effacees.py source.mp4 effacee.mp4 zones.json --bande 840 1020 [--echelle 1.5] [--seuil 28]"""
import argparse, json, subprocess
import numpy as np
from scipy import ndimage
P = argparse.ArgumentParser(); P.add_argument('source'); P.add_argument('effacee'); P.add_argument('sortie')
P.add_argument('--bande', nargs=2, type=int, required=True); P.add_argument('--echelle', type=float, default=1.0)
P.add_argument('--seuil', type=int, default=28); P.add_argument('--min-pixels', type=int, default=60); A = P.parse_args()
def taille(f):
    s = json.loads(subprocess.run(['ffprobe', '-v', 'error', '-select_streams', 'v:0', '-show_entries', 'stream=width,height', '-of', 'json', f],
                                  capture_output=True, text=True).stdout)['streams'][0]; return s['width'], s['height']
W, H = taille(A.source); y0, y1 = A.bande; h = y1 - y0
def lire(f):
    p = subprocess.Popen(['ffmpeg', '-v', 'error', '-i', f, '-vf', f'crop={W}:{h}:0:{y0},format=gray', '-f', 'rawvideo', '-'], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
    while True:
        b = p.stdout.read(W * h)
        if len(b) < W * h: break
        yield np.frombuffer(b, np.uint8).reshape(h, W)
Z = {}; k = A.echelle
for i, (a, b) in enumerate(zip(lire(A.source), lire(A.effacee))):
    m = np.abs(a.astype(np.int16) - b.astype(np.int16)) > A.seuil
    m = ndimage.binary_opening(m, np.ones((2, 2)))
    if m.sum() < A.min_pixels: continue
    ys, xs = np.nonzero(m)
    Z[i] = [round(xs.min() * k), round((ys.min() + y0) * k), round((xs.max() + 1) * k), round((ys.max() + 1 + y0) * k)]
json.dump(Z, open(A.sortie, 'w'))
print(f'{len(Z)} images avec une zone effacée -> {A.sortie}')
