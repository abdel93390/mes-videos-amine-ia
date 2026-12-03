#!/usr/bin/env python3
# Usage : python3 controle_sans_fond.py <base.mp4> <nouvelle.mp4>  (alertes à regarder : la craie en donne aussi)
"""images où la base a un sous-titre (lettres blanches bordées de noir) mais la nouvelle version n'a aucun fond"""
import sys, subprocess, numpy as np
from scipy import ndimage as ndi
base, nouv = sys.argv[1], sys.argv[2]; Y0, Y1 = 1290, 1410; W = 1080; HB = Y1 - Y0; FS = W * HB * 3
lec = lambda p: subprocess.Popen(['ffmpeg', '-v', 'error', '-i', p, '-vf', f'crop={W}:{HB}:0:{Y0}', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], stdout=subprocess.PIPE)
fa, fb = lec(base), lec(nouv); n = 0; L = np.array([0.299, 0.587, 0.114], np.float32); out = []
while True:
    a = fa.stdout.read(FS); b = fb.stdout.read(FS)
    if len(a) < FS or len(b) < FS: break
    a = np.frombuffer(a, np.uint8).reshape(HB, W, 3); b = np.frombuffer(b, np.uint8).reshape(HB, W, 3)
    la = a.astype(np.float32) @ L; s = a.max(-1).astype(int) - a.min(-1)
    cn = (la > 200) & (s < 45) & (ndi.maximum_filter((la < 45).astype(np.uint8), size=11) > 0)
    chg = (np.abs(a.astype(int) - b.astype(int)).max(-1) > 25).sum()
    if cn.sum() > 300 and chg < 2000: out.append((n, int(cn.sum()), int(chg)))
    n += 1
print(n, 'images ;', len(out), 'avec texte mais sans fond :')
print(out)
