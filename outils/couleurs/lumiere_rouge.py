"""Lumière du bouton verte ou bleue -> rouge (le bouton de l'élève ne s'allume qu'en rouge). v1 (17/12/2026, vidéo 31 Nonberry).
Flux yuv444p brut sur l'entrée standard -> flux yuv444p sur la sortie. Hors de la lumière : octets d'origine, au pixel près.
Variables : LARGEUR, HAUTEUR, PLAGES = "i0-i1:x0,y0,x1,y1;..." (images et zone de recherche), TEINTE (teinte rouge cible, OpenCV 0-180)."""
import sys, os, numpy as np, cv2
W, H = int(os.environ['LARGEUR']), int(os.environ['HAUTEUR'])
CIBLE = float(os.environ.get('TEINTE', 176))
PL = []
for p in os.environ['PLAGES'].split(';'):
    a, b = p.split(':'); i0, i1 = map(int, a.split('-')); PL.append((i0, i1, tuple(map(int, b.split(',')))))
FS = W * H * 3

def yuv2bgr(Y, U, V):   # BT.601 plage limitée (défaut de ffmpeg quand la vidéo ne dit rien)
    y = (Y - 16) * 1.164383; u = U - 128.0; v = V - 128.0
    r = y + 1.596027 * v; g = y - 0.391762 * u - 0.812968 * v; b = y + 2.017232 * u
    return np.clip(np.stack([b, g, r], -1), 0, 255)

def bgr2yuv(bgr):
    b, g, r = bgr[..., 0], bgr[..., 1], bgr[..., 2]
    Y = 16 + 0.256788 * r + 0.504129 * g + 0.097906 * b
    U = 128 - 0.148223 * r - 0.290993 * g + 0.439216 * b
    V = 128 + 0.439216 * r - 0.367788 * g - 0.071427 * b
    return Y, U, V

n = 0; dernier = {}
while True:
    buf = sys.stdin.buffer.read(FS)
    if len(buf) < FS: break
    f = np.frombuffer(buf, np.uint8).reshape(3, H, W)
    zone = next(((i0, z) for i0, i1, z in PL if i0 <= n <= i1), None)
    if zone:
        i0, (x0, y0, x1, y1) = zone
        Y, U, V = [f[k, y0:y1, x0:x1].astype(np.float64) for k in range(3)]
        bgr = yuv2bgr(Y, U, V)
        hsv = cv2.cvtColor(bgr.astype(np.float32) / 255.0, cv2.COLOR_BGR2HSV)   # H 0-360, S 0-1, V 0-1
        h, s, v = hsv[..., 0] / 2.0, hsv[..., 1], hsv[..., 2]
        # poids : teinte verte à bleue (38-135), saturée, lumineuse ; fondu doux sur les bords
        wt = np.clip((h - 30) / 10, 0, 1) * np.clip((142 - h) / 10, 0, 1)
        ws = np.clip((s - 0.18) / 0.22, 0, 1)
        wv = np.clip((v - 0.20) / 0.15, 0, 1)
        w = wt * ws * wv
        # seulement autour de la lumière (plus grande tache verte/bleue franche), pas le ciel ni les jeans
        fort = ((w > 0.6) & (s > 0.5) & (v > 0.5)).astype(np.uint8)
        k, lab, st, ce = cv2.connectedComponentsWithStats(fort)
        if k > 1:
            j = 1 + np.argmax(st[1:, 4]); cx, cy = ce[j]; r = max(st[j, 2], st[j, 3]) * 0.9 + 14
            dernier[i0] = (cx, cy, r)
        if i0 in dernier:
            cx, cy, r = dernier[i0]
            yy, xx = np.mgrid[0:y1 - y0, 0:x1 - x0]
            d = np.hypot(xx - cx, yy - cy)
            w = w * np.clip((r - d) / 6, 0, 1)
            w = cv2.GaussianBlur(w.astype(np.float32), (0, 0), 0.8)
            if w.max() > 0.01:
                hsv2 = hsv.copy(); hsv2[..., 0] = CIBLE * 2.0
                rouge = cv2.cvtColor(hsv2, cv2.COLOR_HSV2BGR).astype(np.float64) * 255.0
                Yn, Un, Vn = bgr2yuv(rouge)
                f = f.copy()
                for c, (o, nv) in enumerate(((Y, Yn), (U, Un), (V, Vn))):
                    m = o * (1 - w) + nv * w
                    blk = f[c, y0:y1, x0:x1]
                    blk[...] = np.where(w > 0.004, np.clip(np.round(m), 0, 255), blk).astype(np.uint8)
    sys.stdout.buffer.write(f.tobytes()); n += 1
sys.stderr.write('images: %d\n' % n)
