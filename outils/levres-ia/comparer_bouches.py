"""Contrôle final des lèvres sur la vidéo finie : version sans lèvres | version avec lèvres.
Usage : python3 comparer_bouches.py avant.mp4 apres.mp4 passages.json dossier
  passages.json : [[plan, perso, x, y, a, b, ...], ...] (x, y dans la base 720 : multipliés par 1,5 pour la 1080).
Sorties : planches v06_NN.jpg (8 passages par planche, 3 images par passage : début, milieu, fin, gros plan sur la personne
qui parle, visage suivi par YuNet) et ecarts.json : pour CHAQUE image [n, écart moyen, aire changée, x0, y0, x1, y1].
Lire ensuite : hors passages, l'aire changée doit rester petite (bruit de compression, sans forme) ; regarder toutes les planches
et zoomer sur les fins de passage dans un fondu (tache sombre au coin de la bouche : composer_hd_levres.py --levres-retour).
MYBEET, 03/12/2026 : 9 992 images en 8 min, 90 passages regardés, 1 défaut trouvé (9155-9158)."""
import json, subprocess, sys, os, numpy as np, cv2
V5, V6, PJ, OUTD = sys.argv[1:5]; os.makedirs(OUTD, exist_ok=True)
PS = json.load(open(PJ)); W, H = 1080, 1920
voulu = {}
for k, p in enumerate(PS):
    a, b = p[4], p[5]
    for j, n in enumerate((min(b, a + 3), (a + b) // 2, max(a, b - 3))): voulu.setdefault(n, []).append((k, j))
det = cv2.FaceDetectorYN.create(os.path.expanduser('~/.cache/musetalk/face_detection_yunet_2023mar.onnx'), '', (W, H), 0.5, 0.3, 50)
def flux(v):
    q = subprocess.Popen(['ffmpeg', '-v', 'error', '-i', v, '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-'], stdout=subprocess.PIPE)
    while len(x := q.stdout.read(W * H * 3)) == W * H * 3: yield np.frombuffer(x, np.uint8).reshape(H, W, 3)
cases = {}; stats = []
from scipy import ndimage as nd
for n, (a, b) in enumerate(zip(flux(V5), flux(V6))):
    dd = np.abs(a[::2, ::2].astype(np.int16) - b[::2, ::2].astype(np.int16)).max(-1).astype(np.float32)
    m = nd.gaussian_filter(dd, 2) > 6
    if m.any():
        ys, xs = np.nonzero(m); stats.append([n, round(float(dd.mean()), 3), int(m.sum() * 4), int(xs.min() * 2), int(ys.min() * 2), int(xs.max() * 2), int(ys.max() * 2)])
    else: stats.append([n, round(float(dd.mean()), 3), 0])
    if n not in voulu: continue
    for k, j in voulu[n]:
        p = PS[k]; px, py = p[2] * 1.5, p[3] * 1.5
        _, f = det.detect(b)
        if f is not None and len(f):
            c = min(f, key=lambda v: np.hypot(v[0] + v[2] / 2 - px, v[1] + v[3] / 2 - py))
            cx, cy, s = c[0] + c[2] / 2, c[1] + c[3] * 0.62, max(160, c[2] * 1.1)
        else: cx, cy, s = px, py + 60, 300
        x0, y0 = int(np.clip(cx - s / 2, 0, W - s)), int(np.clip(cy - s / 2, 0, H - s)); s = int(s)
        t = [cv2.resize(im[y0:y0 + s, x0:x0 + s], (200, 200), interpolation=cv2.INTER_AREA) for im in (a, b)]
        d = float(np.abs(a.astype(np.int16) - b.astype(np.int16)).mean())
        cell = np.hstack([t[0], np.full((200, 3, 3), 255, np.uint8), t[1]])
        cv2.putText(cell, f'{k} {p[1][:7]} {n}', (3, 16), 0, 0.45, (0, 255, 255), 1); cv2.putText(cell, f'ecart {d:.2f}', (3, 195), 0, 0.4, (255, 255, 0), 1)
        cases[(k, j)] = cell
rows = []
for k in range(len(PS)):
    r = [cases.get((k, j), np.zeros((200, 403, 3), np.uint8)) for j in range(3)]
    rows.append(np.hstack([r[0], np.full((200, 8, 3), 0, np.uint8), r[1], np.full((200, 8, 3), 0, np.uint8), r[2]]))
for i in range(0, len(rows), 8):
    cv2.imwrite(os.path.join(OUTD, f'v06_{i // 8:02d}.jpg'), np.vstack([np.pad(r, ((0, 4), (0, 0), (0, 0))) for r in rows[i:i + 8]]), [cv2.IMWRITE_JPEG_QUALITY, 85])
json.dump(stats, open(os.path.join(OUTD, 'ecarts.json'), 'w')); print(len(stats), 'images comparées ;', len(cases), 'cases ;', (len(rows) + 7) // 8, 'planches dans', OUTD)
