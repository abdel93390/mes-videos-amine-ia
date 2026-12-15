"""Suit un bouton rond (contour noir) image par image, en avant ET en arrière depuis un instant connu.
usage: suivre_bouton.py video "t0:t1:tm:x:y:R[:interieur];..." [seuil] > regles.json"""
import cv2, numpy as np, sys, json
f = sys.argv[1]; c = cv2.VideoCapture(f); fps = c.get(5)
seuil = float(sys.argv[3]) if len(sys.argv) > 3 else 0.5
out = []
def modele(R):
    n = 2 * R + 13; o = R + 6
    t = np.zeros((n, n), np.float32); m = np.zeros((n, n), np.uint8)
    yy, xx = np.mgrid[:n, :n]; d = np.hypot(xx - o, yy - o)
    t[d > R] = 1.0
    m[(d > 0.72 * R) & (d <= R + 5)] = 255
    return t, m, o
def cherche(g, x, y, R, s):
    best = None
    for RR in (R - 1, R, R + 1):
        tp, m, o = modele(RR)
        x0, y0 = int(max(x - s - o, 0)), int(max(y - s - o, 0))
        z = g[y0:int(y) + s + o + 1, x0:int(x) + s + o + 1]
        if z.shape[0] < tp.shape[0] or z.shape[1] < tp.shape[1]: continue
        res = np.nan_to_num(cv2.matchTemplate(z, tp, cv2.TM_CCOEFF_NORMED, mask=m), nan=-1, posinf=-1, neginf=-1)
        _, sc, _, p = cv2.minMaxLoc(res)
        if best is None or sc > best[0]: best = (sc, x0 + p[0] + o, y0 + p[1] + o, RR)
    return best
for sp in sys.argv[2].split(';'):
    v = [float(a) for a in sp.split(':')]
    t0, t1, tm, x, y, R = v[:6]; inter = v[6] if len(v) > 6 else 0.86; R = int(R)
    k0, k1, km = int(round(t0 * fps)), int(round(t1 * fps)), int(round(tm * fps))
    c.set(cv2.CAP_PROP_POS_FRAMES, k0); G = []
    for k in range(k0, k1):
        ok, im = c.read()
        if not ok: break
        G.append(cv2.cvtColor(im, cv2.COLOR_BGR2GRAY).astype(np.float32) / 255)
    res = {}
    for sens in (1, -1):
        xx, yy, RR = x, y, R; first = True
        rng = range(km - k0, len(G)) if sens == 1 else range(km - k0 - 1, -1, -1)
        for i in rng:
            b = cherche(G[i], xx, yy, RR, 25 if first else 10); first = False
            if b and b[0] > seuil:
                _, xx, yy, RR = b; res[i] = (xx, yy, RR, b[0])
    pts = [((k0 + i) / fps,) + res[i] if i in res else ((k0 + i) / fps, None, None, R, 0) for i in range(len(G))]
    seg = []
    for p in pts + [(None, None, None, None, 0)]:
        if p[1] is None:
            if len(seg) >= 3:
                xs = np.convolve([q[1] for q in seg], np.ones(3) / 3, 'same'); ys = np.convolve([q[2] for q in seg], np.ones(3) / 3, 'same')
                xs[0], xs[-1], ys[0], ys[-1] = seg[0][1], seg[-1][1], seg[0][2], seg[-1][2]
                z = [[round(q[0], 4), round(a - q[3] * inter, 1), round(b - q[3] * inter, 1), round(2 * q[3] * inter, 1), round(2 * q[3] * inter, 1)] for q, a, b in zip(seg, xs, ys)]
                out.append({"led": True, "debut": round(seg[0][0] - 0.5 / fps, 4), "fin": round(seg[-1][0] + 0.5 / fps, 4), "chroma": -999, "Lmin": -999, "zones": z})
            seg = []
        else:
            seg.append(p)
    print('# %.2f-%.2f : %d images, %d perdues' % (t0, t1, len(pts), sum(1 for p in pts if p[1] is None)), file=sys.stderr)
json.dump(out, sys.stdout)
