#!/usr/bin/env python3
# Usage : python3 controle_texte_reecrit.py <base.mp4> <nouvelle.mp4>  (fond_sombre_fini.py --redessine, FB1464 v22)
"""le texte écrit dans la nouvelle version est-il celui de la base, image par image ?
base : lettres blanches bordées de noir ; nouvelle : lettres blanches ou roses. Écarts groupés."""
import sys, subprocess, numpy as np
from scipy import ndimage as ndi
base, nouv = sys.argv[1], sys.argv[2]; Y0, Y1 = 1290, 1410; W = 1080; HB = Y1 - Y0; FS = W * HB * 3
lec = lambda p: subprocess.Popen(['ffmpeg', '-v', 'error', '-i', p, '-vf', f'crop={W}:{HB}:0:{Y0}', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], stdout=subprocess.PIPE)
fa, fb = lec(base), lec(nouv); n = 0; L = np.array([0.299, 0.587, 0.114], np.float32); bad = []
while True:
    a = fa.stdout.read(FS); b = fb.stdout.read(FS)
    if len(a) < FS or len(b) < FS: break
    a = np.frombuffer(a, np.uint8).reshape(HB, W, 3); b = np.frombuffer(b, np.uint8).reshape(HB, W, 3)
    la = a.astype(np.float32) @ L; sa = a.max(-1).astype(int) - a.min(-1)
    A = (la > 200) & (sa < 45) & (ndi.maximum_filter((la < 45).astype(np.uint8), size=11) > 0)
    lb = b.astype(np.float32) @ L; sb = b.max(-1).astype(int) - b.min(-1); bi = b.astype(int)
    boite = ndi.binary_fill_holes(ndi.binary_closing(lb < 30, iterations=6))
    Bt = (((lb > 200) & (sb < 45)) | ((bi[..., 0] > 170) & (bi[..., 1] < 80) & (bi[..., 2] > 60))) & ndi.binary_dilation(boite, iterations=2)
    if Bt.sum() > 150:  # du texte réécrit
        A2 = A & boite
        rap = (A2 & ndi.binary_dilation(Bt, iterations=2)).sum() / max(1, A2.sum())
        pre = (Bt & ndi.binary_dilation(A, iterations=2)).sum() / Bt.sum()
        if pre < 0.75 or (A2.sum() > 200 and rap < 0.75): bad.append((n, round(float(pre), 2), round(float(rap), 2)))
    n += 1
gr = []
for x in bad:
    if gr and x[0] - gr[-1][1] <= 1: gr[-1][1] = x[0]; gr[-1][2] = min(gr[-1][2], x[1]); gr[-1][3] = min(gr[-1][3], x[2])
    else: gr.append([x[0], x[0], x[1], x[2]])
print(n, 'images ;', len(bad), 'avec un texte différent de la base ;', len(gr), 'passages :')
for g in gr: print(g[0], g[1], f'{g[0] / 24:.2f}s', 'pre', g[2], 'rap', g[3])
