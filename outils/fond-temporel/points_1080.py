"""Derniers points sombres (restes des contours des anciennes lettres) repérés DIRECTEMENT sur la base 1080 après l'IA de netteté.
Usage test : python3 points_1080.py test <base_1080.mp4> <vmake_zones.json> <dossier> n1 n2 ...
Usage     : python3 points_1080.py <base_1080.mp4> <vmake_zones.json> <sortie.mp4>"""
import json, subprocess, sys
import numpy as np
from scipy import ndimage as nd
from PIL import Image

Y0, Y1 = 1275, 1464; HB = Y1 - Y0; W = 1080
SEUIL = 7


def detecter(B, rects):
    """B : bande 1080 (HBx1080x3) -> masque des points"""
    zone = np.zeros(B.shape[:2], bool)
    for x0, y0, x1, y1 in rects:
        x0, y0, x1, y1 = [int(round(v * 1.5)) for v in (x0, y0, x1, y1)]
        y0, y1 = max(y0, Y0) - Y0, min(y1, Y1) - Y0
        if y1 > y0: zone[max(0, y0 - 10):y1 + 10, max(0, x0 - 10):x1 + 10] = True
    if not zone.any(): return zone
    f = B.astype(np.int16); moy = f.mean(-1); sat = f.max(-1) - f.min(-1)
    R, G, Bc = f[..., 0], f[..., 1], f[..., 2]
    q = nd.percentile_filter(moy[::4, ::4], 30, size=(7, 7))   # fond local (calculé en petit : beaucoup plus rapide)
    fond = nd.zoom(q, (moy.shape[0] / q.shape[0], moy.shape[1] / q.shape[1]), order=1)[:moy.shape[0], :moy.shape[1]]
    craie = nd.binary_dilation(moy > fond + 35, iterations=3)
    th = nd.grey_closing(moy, size=(7, 7)) - moy   # « chapeau noir » : traits et points sombres fins
    dense = nd.uniform_filter((moy > fond + 35).astype(np.float32), 41) > 0.03   # près des dessins à la craie : on n'y touche pas
    sombre = (th > SEUIL) & (moy < fond + 4) & (sat < 70) & zone & ~craie & ~dense
    peau = (R - G > 25) & (G - Bc > 8) & (R > 110)
    gros = (moy < 0.55 * np.median(moy)) | peau | (sat > 90)
    lab, k = nd.label(gros)
    if k:
        t = nd.sum(gros, lab, range(1, k + 1)); gros = np.isin(lab, np.nonzero(t >= 1200)[0] + 1)
    sombre &= ~nd.binary_dilation(gros, iterations=4)
    lab, k = nd.label(sombre)
    if not k: return sombre
    t = nd.sum(sombre, lab, range(1, k + 1))
    m = np.isin(lab, np.nonzero((t >= 3) & (t <= 600))[0] + 1)
    return nd.binary_dilation(m, iterations=2)


def remplir(img, m, sigma):
    ok = (~m).astype(np.float32); x = img.astype(np.float32)
    l = nd.gaussian_filter(x * ok[..., None], (sigma, sigma, 0)) / np.maximum(nd.gaussian_filter(ok, sigma), 1e-3)[..., None]
    out = img.copy(); out[m] = np.clip(l[m], 0, 255).astype(np.uint8); return out


if __name__ == '__main__':
    if sys.argv[1] == 'test':
        BASE, ZON, OUTD = sys.argv[2:5]; ns = [int(v) for v in sys.argv[5:]]
        zones = {int(k): v for k, v in json.load(open(ZON))['zones'].items()}
        for n in ns:
            raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', BASE, '-vf', f"select='eq(n\\,{n})'", '-frames:v', '1',
                                  '-fps_mode', 'passthrough', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], capture_output=True).stdout
            B = np.frombuffer(raw, np.uint8).reshape(1920, W, 3)[Y0:Y1]
            m = detecter(B, zones.get(n, []))
            N = remplir(B, m, 6) if m.any() else B
            vis = B.copy(); vis[m] = (255, 0, 0)
            Image.fromarray(np.vstack([B, vis, N])).save(f'{OUTD}/p{n}.png')
            print(n, int(m.sum()), 'px', nd.label(m)[1], 'amas')
        sys.exit()
    BASE, ZON, OUT = sys.argv[1:4]
    zones = {int(k): v for k, v in json.load(open(ZON))['zones'].items()}
    H = 1920; S = W * H * 3
    lb = subprocess.Popen(['ffmpeg', '-v', 'error', '-i', BASE, '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], stdout=subprocess.PIPE)
    ec = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', '24', '-i', '-',
                          '-c:v', 'libx264', '-crf', '14', '-preset', 'fast', '-pix_fmt', 'yuv420p', OUT], stdin=subprocess.PIPE)
    n = 0; touches = 0; px = 0
    while True:
        x = lb.stdout.read(S)
        if len(x) < S: break
        if zones.get(n) and not (3905 <= n <= 3955):
            fr = np.frombuffer(x, np.uint8).reshape(H, W, 3).copy()
            m = detecter(fr[Y0:Y1], zones[n])
            if m.any():
                fr[Y0:Y1] = remplir(fr[Y0:Y1], m, 6); x = fr.tobytes(); touches += 1; px += int(m.sum())
        ec.stdin.write(x); n += 1
    ec.stdin.close(); ec.wait()
    print(f'{n} images, {touches} retouchées, {px} pixels remplis')
