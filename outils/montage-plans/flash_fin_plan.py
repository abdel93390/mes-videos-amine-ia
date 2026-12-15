#!/usr/bin/env python3
"""Cherche les « flashs » dans une vidéo montée : 1 à 3 images d'une autre scène entre deux plans (ou tout à la fin).

Cause (15/12/2026) : un plan dont la fin tombe juste avant une coupure de la pub d'origine (ex. fin 5,09 s, coupure à
5,100 s) garde la 1re image de la scène suivante (découpage ffmpeg arrondi à l'image), ralentie elle peut durer 2-3
images. Si le plan d'après dans le montage est une autre scène, on voit un flash (boîte d'une autre marque, bouton
allumé...). Une planche (1 image toutes les 0,75 s) ne le montre presque jamais.

Usage : python3 flash_fin_plan.py <video.mp4> [autres.mp4 ...] [--images <dossier>]
  -> liste des flashs (temps de sortie) ; avec --images, une bande des images autour de chaque flash.
Réparer : dans le plan JSON, finir le plan 0,04 s avant la coupure de la source (vérifier que la voix tient encore,
sinon baisser "vitesse"), puis remonter et relancer ce contrôle.
"""
import os
import subprocess
import sys

import numpy as np

VERSION = 'v1'
W, H = 90, 160


def images(f):
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', f, '-vf', 'scale=%d:%d' % (W, H), '-f', 'rawvideo',
                          '-pix_fmt', 'gray', '-'], capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.uint8).reshape(-1, H, W).astype(np.float32)


def cadence(f):
    a, b = subprocess.run(['ffprobe', '-v', 'error', '-select_streams', 'v:0', '-show_entries', 'stream=r_frame_rate',
                           '-of', 'csv=p=0', f], capture_output=True, text=True).stdout.strip().split('/')
    return float(a) / float(b)


def coupures(a):
    """indices n des images qui commencent une nouvelle scène (saut net par rapport à l'image n-1)."""
    d = np.abs(np.diff(a, axis=0)).mean((1, 2))
    c = []
    for k in range(len(d)):
        loc = np.median(d[max(0, k - 6):k + 7])
        if d[k] > 25 and d[k] > 3 * max(loc, 2):
            c.append(k + 1)
    return c


def flashs(f):
    a = images(f)
    c = coupures(a)
    res = []
    for x, y in zip(c, c[1:]):
        if y - x <= 3:
            res.append((x, y - x))
    if c and len(a) - c[-1] <= 3:
        res.append((c[-1], len(a) - c[-1]))
    return res, len(a)


def bande(f, n, fps, sortie):
    t0 = max(n - 3, 0) / fps
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-ss', '%.3f' % t0, '-i', f, '-frames:v', '1', '-update', '1', '-vf',
                    'scale=216:384,tile=8x1', sortie], check=True)


def main():
    args = sys.argv[1:]
    dossier = None
    if '--images' in args:
        i = args.index('--images'); dossier = args[i + 1]; del args[i:i + 2]
        os.makedirs(dossier, exist_ok=True)
    if not args:
        sys.exit(__doc__)
    total = 0
    for f in args:
        fps = cadence(f)
        res, n = flashs(f)
        total += len(res)
        for k, (i, nb) in enumerate(res):
            print('%s : %d image(s) d\'une autre scène à %.2f s%s' % (os.path.basename(f), nb, i / fps,
                                                                    ' (FIN de la vidéo)' if i + nb >= n else ''))
            if dossier:
                bande(f, i, fps, os.path.join(dossier, '%s_flash%d.jpg' % (os.path.splitext(os.path.basename(f))[0], k + 1)))
        if not res:
            print('%s : aucun flash (%s)' % (os.path.basename(f), VERSION))
    sys.exit(1 if total else 0)


if __name__ == '__main__':
    main()
