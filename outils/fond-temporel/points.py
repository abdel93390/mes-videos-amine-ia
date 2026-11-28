"""Efface les derniers petits points sombres laissés dans la zone des anciens sous-titres (restes d'ombre, souvent au bord de la main).
Usage : python3 points.py <clean_720.mp4> <vmake_zones.json> <base_1080.mp4> <sortie_1080.mp4>
Repérage sur la vidéo nettoyée en 720 (celle qui a servi à la base 1080) : dans les rectangles des sous-titres d'origine,
un petit amas (3 à 400 px) nettement plus sombre que le tableau autour, ni main, ni manche, ni objet coloré.
Remplissage sur la base 1080 par les pixels voisins (moyenne pondérée), seulement sur ces points."""
import json, subprocess, sys
import numpy as np
from scipy import ndimage as nd

Y0, Y1 = 850, 976


def detecter(C, rects):
    """C : bande 720 (126x720x3) ; rects : rectangles des sous-titres (coordonnées image) -> masque des points"""
    zone = np.zeros(C.shape[:2], bool)
    for x0, y0, x1, y1 in rects:
        y0, y1 = max(y0, Y0) - Y0, min(y1, Y1) - Y0
        if y1 > y0: zone[max(0, y0 - 8):y1 + 8, max(0, x0 - 8):x1 + 8] = True
    if not zone.any(): return zone
    f = C.astype(np.int16); moy = f.mean(-1); sat = f.max(-1) - f.min(-1)
    R, G, B = f[..., 0], f[..., 1], f[..., 2]
    fond = nd.median_filter(moy, size=(21, 21))
    sombre = (moy < fond - 22) & (sat < 60) & zone
    # main et manche : grands amas de peau ou de sombre neutre
    peau = (R - G > 25) & (G - B > 8) & (R > 110)
    gros = (moy < 0.55 * np.median(moy)) | peau
    lab, k = nd.label(gros)
    if k:
        t = nd.sum(gros, lab, range(1, k + 1)); gros = np.isin(lab, np.nonzero(t >= 600)[0] + 1)
    sombre &= ~nd.binary_dilation(gros, iterations=2)
    lab, k = nd.label(sombre)
    if not k: return sombre
    t = nd.sum(sombre, lab, range(1, k + 1))
    m = np.isin(lab, np.nonzero((t >= 3) & (t <= 400))[0] + 1)
    return nd.binary_dilation(m, iterations=2)


def remplir(img, m, sigma):
    ok = (~m).astype(np.float32); x = img.astype(np.float32)
    l = nd.gaussian_filter(x * ok[..., None], (sigma, sigma, 0)) / np.maximum(nd.gaussian_filter(ok, sigma), 1e-3)[..., None]
    out = img.copy(); out[m] = np.clip(l[m], 0, 255).astype(np.uint8); return out


if __name__ == '__main__':
    C720, ZON, BASE, OUT = sys.argv[1:5]
    zones = {int(k): v for k, v in json.load(open(ZON))['zones'].items()}
    b7 = 720 * 126 * 3; W, H = 1080, 1920; S = W * H * 3; y0h, y1h = int(Y0 * 1.5), int(Y1 * 1.5)
    lc = subprocess.Popen(['ffmpeg', '-v', 'error', '-i', C720, '-vf', f'crop=720:{Y1 - Y0}:0:{Y0}', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], stdout=subprocess.PIPE)
    lb = subprocess.Popen(['ffmpeg', '-v', 'error', '-i', BASE, '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], stdout=subprocess.PIPE)
    ec = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', '24', '-i', '-',
                          '-c:v', 'libx264', '-crf', '14', '-preset', 'fast', '-pix_fmt', 'yuv420p', OUT], stdin=subprocess.PIPE)
    n = 0; touches = 0; px = 0
    while True:
        c = lc.stdout.read(b7); x = lb.stdout.read(S)
        if len(x) < S: break
        if len(c) == b7 and zones.get(n):
            m = detecter(np.frombuffer(c, np.uint8).reshape(Y1 - Y0, 720, 3), zones[n])
            if m.any():
                m15 = np.repeat(np.repeat(m, 3, 0), 3, 1)[::2, ::2]  # x1,5
                m15 = nd.binary_dilation(m15[:y1h - y0h, :W], iterations=1)
                fr = np.frombuffer(x, np.uint8).reshape(H, W, 3).copy()
                fr[y0h:y1h] = remplir(fr[y0h:y1h], m15, 7)
                x = fr.tobytes(); touches += 1; px += int(m.sum())
        ec.stdin.write(x); n += 1
    ec.stdin.close(); ec.wait()
    print(f'{n} images, {touches} retouchées, {px} pixels (720) remplis')
