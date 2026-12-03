"""Pose sur le nouveau plan de fin (Kling, 1080, 239 images = images 9753..9991 de la v05) :
badges fixes (calques.npz), sous-titres de la v05 (lettres recopiées) sur un fond sombre arrondi refait sur le nouveau décor.
Usage : python3 habiller_fin.py <dossier kie_fin> <plan_1080.mp4> <sortie_sans_perte.mp4> [--apercu k1,k2 ...]"""
import numpy as np, cv2, json, sys, subprocess
from PIL import Image, ImageDraw
K, E, S = sys.argv[1:4]
apercu = set(int(x) for x in sys.argv[sys.argv.index('--apercu') + 1].split(',')) if '--apercu' in sys.argv else set()
W, H, N0, D0 = 1080, 1920, 9735, 9753
F = np.load(f'{K}/v05_shot.npy', mmap_mode='r')          # BGR, images 9735..9991
Z = np.load(f'{K}/calques.npz'); meta = Z['meta']
badges = [(int(meta[i][0]), int(meta[i][1]), Z[f'{n}_c'].astype(np.float32), Z[f'{n}_a']) for i, n in enumerate(['offerte', 'garantie', 'lien'])]
BX = json.load(open(f'{K}/boites.json'))
# plan des sous-titres : (boîte, image de la v05 d'où viennent les lettres) ; trous courts : le texte précédent reste (pas de fond vide)
plan = {}
for i, b in enumerate(BX):
    fin = BX[i + 1]['debut'] - 1 if i + 1 < len(BX) and BX[i + 1]['debut'] - b['fin'] <= 7 else b['fin']
    deb = D0 if i == 0 else b['debut']
    for n in range(deb, fin + 1): plan[n] = (b, min(max(n, b['debut']), b['fin']))
def boite(bw, bh, r=28):
    s = 4; m = Image.new('L', (bw * s, bh * s), 0)
    ImageDraw.Draw(m).rounded_rectangle([0, 0, bw * s - 1, bh * s - 1], radius=r * s, fill=255)
    return np.asarray(m.resize((bw, bh), Image.LANCZOS), np.float32) / 255
MB = {}
LUM = np.array([0.114, 0.587, 0.299], np.float32)
def sous_titre(out, n):
    b, src = plan[n]; x0, y0, x1, y1 = b['boite']
    key = (x0, y0, x1, y1)
    if key not in MB: MB[key] = boite(x1 - x0, y1 - y0)
    m = MB[key][..., None] * 0.8
    reg = out[y0:y1, x0:x1].astype(np.float32)
    reg = reg * (1 - m) + 12 * m
    v = np.asarray(F[src - N0][y0:y1, x0:x1], np.float32)
    lum = v @ LUM; Bc, Gc, Rc = v[..., 0], v[..., 1], v[..., 2]
    core = ((lum > 150) | ((Rc > 150) & (Gc < 110) & (Rc - Bc > 40))).astype(np.uint8)
    core[:3] = 0; core[-3:] = 0; core[:, :3] = 0; core[:, -3:] = 0
    nl, lab, st, _ = cv2.connectedComponentsWithStats(core, 8)
    keep = np.zeros_like(core)
    for j in range(1, nl):
        if st[j, 4] >= 6: keep[lab == j] = 1
    L = cv2.dilate(keep, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (13, 13))).astype(np.float32)
    L = cv2.GaussianBlur(L, (0, 0), 1.2)[..., None] * (MB[key][..., None] > 0.99)
    out[y0:y1, x0:x1] = np.clip(L * v + (1 - L) * reg + 0.5, 0, 255).astype(np.uint8)
    return out
pr = subprocess.Popen(['ffmpeg', '-v', 'error', '-i', E, '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-'], stdout=subprocess.PIPE)
wr = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-s', f'{W}x{H}', '-r', '30', '-i', '-',
                       '-c:v', 'libx264', '-qp', '0', '-preset', 'ultrafast', '-pix_fmt', 'yuv444p', S], stdin=subprocess.PIPE)
k = 0
while True:
    buf = pr.stdout.read(W * H * 3)
    if len(buf) < W * H * 3: break
    n = D0 + k
    out = np.frombuffer(buf, np.uint8).reshape(H, W, 3).copy()
    for y0, t0, C, A in badges:
        f = 0.0 if n < t0 else (0.5 if n == t0 else 1.0)
        if f:
            h = A.shape[0]; a = (A * f)[..., None]
            out[y0:y0 + h] = np.clip(a * C + (1 - a) * out[y0:y0 + h].astype(np.float32) + 0.5, 0, 255).astype(np.uint8)
    if n in plan: out = sous_titre(out, n)
    wr.stdin.write(out.tobytes())
    if k in apercu: cv2.imwrite(f'{K}/hab_{k:03d}.png', out)
    k += 1
wr.stdin.close(); wr.wait(); print(k, 'images ->', S)
