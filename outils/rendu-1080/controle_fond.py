"""Relit toute la vidéo : pour chaque image, y a-t-il un sous-titre français (dans la version d'avant) et un fond (dans la nouvelle) ?
Affiche les moments où un sous-titre est à l'écran SANS fond, et ceux où le fond est là SANS sous-titre."""
import subprocess, sys, numpy as np
from scipy import ndimage as ndi
avant, apres = sys.argv[1], sys.argv[2]
W, H = 540, 190  # bande 1180-1560 réduite de moitié
def lire(v):
    p = subprocess.Popen(['ffmpeg', '-v', 'error', '-i', v, '-vf', 'crop=1080:380:0:1180,scale=540:190', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], stdout=subprocess.PIPE)
    while True:
        b = p.stdout.read(W * H * 3)
        if len(b) < W * H * 3: return
        yield np.frombuffer(b, np.uint8).reshape(H, W, 3)
txt, fond = [], []
for a, b in zip(lire(avant), lire(apres)):
    fa = a.astype(np.int32); la = (299 * fa[..., 0] + 587 * fa[..., 1] + 114 * fa[..., 2]) // 1000
    fb = b.astype(np.int32); lb = (299 * fb[..., 0] + 587 * fb[..., 1] + 114 * fb[..., 2]) // 1000
    blanc = (la > 235) & (fa.max(-1) - fa.min(-1) < 30)
    noir = ndi.maximum_filter((la < 30).astype(np.uint8), size=5).astype(bool)
    txt.append(int((blanc & noir)[:, 75:465].sum()))
    fond.append(int(((la - lb) > 15).sum()))
np.save(sys.argv[3], np.array([txt, fond]))
print(len(txt), 'images')
