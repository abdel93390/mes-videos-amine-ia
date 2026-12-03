#!/usr/bin/env python3
"""Plan refait par Higgsfield (24 i/s) -> segment 30 i/s, couleurs calées sur l'entrée.

usage : hf_integrer.py entree_30ips.mp4 hf_24ips.mp4 sortie.mp4 nb_images [--masque_bas Y]
- couleurs : correspondance d'histogrammes par canal, mesurée hors du produit (au-dessus de Y)
- cadence : images intermédiaires par flux optique (DIS), pas de doublons ni de fondu
- sortie sans perte (qp 0, yuv444p) comme les autres segments
"""
import subprocess, sys, numpy as np, cv2

ent, hf, out, n = sys.argv[1], sys.argv[2], sys.argv[3], int(sys.argv[4])
ybas = int(sys.argv[sys.argv.index('--masque_bas') + 1]) if '--masque_bas' in sys.argv else 1000


def rd(f):
    p = subprocess.run(['ffprobe', '-v', 'error', '-select_streams', 'v', '-show_entries', 'stream=width,height',
                        '-of', 'csv=p=0', f], capture_output=True, text=True).stdout.strip().split(',')
    w, h = int(p[0]), int(p[1])
    raw = subprocess.run(['ffmpeg', '-nostdin', '-v', 'error', '-i', f, '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-'],
                         capture_output=True).stdout
    return np.frombuffer(raw, np.uint8).reshape(-1, h, w, 3)


E, H = rd(ent), rd(hf)
fe = 30.0
num, den = subprocess.run(['ffprobe', '-v', 'error', '-select_streams', 'v', '-show_entries', 'stream=r_frame_rate',
                           '-of', 'csv=p=0', hf], capture_output=True, text=True).stdout.strip().split('/')
fh = float(num) / float(den)  # 24 en général
print(f'entrée {len(E)} images, higgsfield {len(H)} images à {fh} i/s -> {n} images à 30 i/s')

# 1) LUT de couleur par canal (hors produit), sur des couples d'images au même instant
# droite a + b.x par canal, ajustée pixel à pixel (les deux vidéos sont alignées à moins de 3 px),
# sur une image floutée pour ne pas dépendre des détails ; pente bornée pour rester douce
lut = np.zeros((3, 256), np.uint8)
xs = [[], [], []]; ys = [[], [], []]
for k in range(0, len(H), 3):
    i = min(int(round(k * fe / fh)), len(E) - 1)
    a = cv2.GaussianBlur(E[i, :ybas], (0, 0), 6)[::8, ::8]; b = cv2.GaussianBlur(H[k, :ybas], (0, 0), 6)[::8, ::8]
    ok = np.abs(a.astype(int) - b.astype(int)).max(-1) < 25  # écarte les zones qui ont bougé
    for c in range(3):
        xs[c].append(b[..., c][ok]); ys[c].append(a[..., c][ok])
for c in range(3):
    x = np.concatenate(xs[c]).astype(np.float64); y = np.concatenate(ys[c]).astype(np.float64)
    bb, aa = np.polyfit(x, y, 1); bb = float(np.clip(bb, 0.94, 1.06)); aa = float(np.mean(y - bb * x))
    lut[c] = np.clip(aa + bb * np.arange(256), 0, 255).round().astype(np.uint8)
    print(f'canal {"BGR"[c]} : y = {aa:.2f} + {bb:.4f} x  (64->{lut[c][64]} 128->{lut[c][128]} 192->{lut[c][192]})')
Hc = np.stack([np.stack([cv2.LUT(H[k][:, :, c], lut[c]) for c in range(3)], -1) for k in range(len(H))])

# 2) cadence 24 -> 30 par flux optique
dis = cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_MEDIUM)
hgt, wid = Hc.shape[1:3]
gx, gy = np.meshgrid(np.arange(wid, dtype=np.float32), np.arange(hgt, dtype=np.float32))
cache = {}


def flows(k):
    if k not in cache:
        a = cv2.cvtColor(Hc[k], cv2.COLOR_BGR2GRAY); b = cv2.cvtColor(Hc[k + 1], cv2.COLOR_BGR2GRAY)
        cache[k] = (dis.calc(a, b, None), dis.calc(b, a, None))
    return cache[k]


pr = subprocess.Popen(['ffmpeg', '-nostdin', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-s',
                       f'{wid}x{hgt}', '-r', '30', '-i', '-', '-c:v', 'libx264', '-qp', '0', '-preset', 'ultrafast',
                       '-pix_fmt', 'yuv444p', '-r', '30', out], stdin=subprocess.PIPE)
for j in range(n):
    p = j * fh / fe; k = min(int(np.floor(p)), len(Hc) - 1); a = p - k
    if k >= len(Hc) - 1 or a < 1e-3:
        img = Hc[k]
    else:
        f01, f10 = flows(k)
        w0 = cv2.remap(Hc[k], gx + a * f10[..., 0], gy + a * f10[..., 1], cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
        w1 = cv2.remap(Hc[k + 1], gx + (1 - a) * f01[..., 0], gy + (1 - a) * f01[..., 1], cv2.INTER_LINEAR,
                       borderMode=cv2.BORDER_REPLICATE)
        img = cv2.addWeighted(w0, 1 - a, w1, a, 0)
    pr.stdin.write(np.ascontiguousarray(img).tobytes())
pr.stdin.close(); pr.wait()
print('ok', out)
