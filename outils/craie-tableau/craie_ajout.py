"""Ajoute un texte écrit à la craie sur une pub « tableau noir » (ex. l'offre, le nom de la marque), qui s'écrit au moment où la voix le dit,
passe DERRIÈRE la main et reste jusqu'à la fin du plan. Marche sur la base vidéo à n'importe quelle taille (positions données en 720x1280).
Usage : python3 craie_ajout.py <config.json> <entree.mp4> <sortie.mp4>
config : {"police": ".../ArchitectsDaughter-Regular.ttf", "echelle": 1.5,
          "textes": [{"texte": "2 ACHETÉES = 1 OFFERTE", "x": 360, "y": 140, "cap": 42, "angle": -2, "plan": [4588, 4841],
                      "ecrire": [[4588, 4607, 0, 10], [4612, 4639, 11, 22]]}]}
  x, y : centre du texte (coordonnées 720x1280) ; cap : hauteur des capitales (720) ; plan : images où le texte existe ;
  ecrire : [image début, image fin, 1er caractère, caractère de fin (exclu)] : chaque morceau s'écrit de gauche à droite pendant ces images."""
import json, subprocess, sys
import numpy as np
from scipy import ndimage as nd
from PIL import Image, ImageDraw, ImageFont

CFG = json.load(open(sys.argv[1])); ENT, SOR = sys.argv[2:4]
K = CFG.get('echelle', 1.0); CRAIE = np.array([233, 236, 229], np.float32)
pr = json.loads(subprocess.run(['ffprobe', '-v', 'error', '-select_streams', 'v', '-show_entries', 'stream=width,height,r_frame_rate', '-of', 'json', ENT],
                               capture_output=True, text=True).stdout)['streams'][0]
W, H = pr['width'], pr['height']; FPS = pr['r_frame_rate']


def calque(t):
    """renvoie (alpha HxW du texte entier, carte de l'abscisse du texte par pixel, boîte, abscisses des caractères)"""
    f0 = ImageFont.truetype(CFG['police'], 100); bb = f0.getbbox('H'); cap100 = bb[3] - bb[1]
    taille = max(8, int(100 * t['cap'] * K / cap100)); f = ImageFont.truetype(CFG['police'], taille)
    s = t['texte']; tw = f.getlength(s); capb = f.getbbox('H'); cap = capb[3] - capb[1]
    cw, ch = int(tw + 40 * K), int(cap * 2.2 + 40 * K)
    im = Image.new('L', (cw, ch), 0); d = ImageDraw.Draw(im)
    x0 = 20 * K; ytop = (ch - cap) / 2
    d.text((x0, ytop - capb[1]), s, font=f, fill=255, stroke_width=1 if taille >= 50 else 0, stroke_fill=255)
    xs = [x0 + f.getlength(s[:i]) for i in range(len(s) + 1)]
    a = np.array(im, np.float32) / 255
    rng = np.random.default_rng(len(s))
    tex = np.clip(0.80 + 0.22 * nd.gaussian_filter(rng.standard_normal(a.shape), 0.9 * K) * 2.2, 0.45, 1.0)
    a = nd.gaussian_filter(a, 0.45 * K) * tex
    xmap = np.tile(np.arange(cw, dtype=np.float32), (ch, 1))
    ang = t.get('angle', 0)
    if ang:
        a = np.array(Image.fromarray((a * 255).astype(np.uint8)).rotate(ang, resample=Image.BICUBIC, expand=True), np.float32) / 255
        xmap = np.array(Image.fromarray(xmap).rotate(ang, resample=Image.NEAREST, expand=True, fillcolor=1e6), np.float32)
    hh, ww = a.shape; cx, cy = t['x'] * K, t['y'] * K
    X0, Y0 = int(round(cx - ww / 2)), int(round(cy - hh / 2))
    return a, xmap, (X0, Y0), xs


def main_bras(f):
    f = f.astype(np.int16); R, G, B = f[..., 0], f[..., 1], f[..., 2]
    peau = (R - G > 25) & (G - B > 8) & (R - B > 45) & (R > 110)
    manche = (f.max(-1) < 70) & ((f.max(-1) - f.min(-1)) < 15) & (np.abs(G - R) < 12)
    m = peau | manche; lab, k = nd.label(m)
    if k:
        t = nd.sum(m, lab, range(1, k + 1)); m = np.isin(lab, np.nonzero(t >= 300 * K * K)[0] + 1)
    return nd.binary_dilation(m, iterations=int(4 * K))


TX = []
for t in CFG['textes']:
    a, xmap, (X0, Y0), xs = calque(t); TX.append((t, a, xmap, X0, Y0, xs))
lect = subprocess.Popen(['ffmpeg', '-v', 'error', '-i', ENT, '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], stdout=subprocess.PIPE)
ecr = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', FPS, '-i', '-',
                       '-c:v', 'libx264', '-qp', '0', '-preset', 'ultrafast', '-pix_fmt', 'yuv444p', SOR], stdin=subprocess.PIPE)
S = W * H * 3; n = 0; faits = 0
while True:
    buf = lect.stdout.read(S)
    if len(buf) < S: break
    actifs = [x for x in TX if x[0]['plan'][0] <= n <= x[0]['plan'][1]]
    if actifs:
        img = np.frombuffer(buf, np.uint8).reshape(H, W, 3).copy()
        for t, a, xmap, X0, Y0, xs in actifs:
            # abscisse écrite jusqu'ici
            lim = xs[0]
            for e0, e1, c0, c1 in t['ecrire']:
                if n >= e1: lim = xs[c1]
                elif n >= e0: lim = xs[c0] + (xs[c1] - xs[c0]) * (n - e0 + 1) / max(1, e1 - e0 + 1)
            hh, ww = a.shape
            y0, y1, x0, x1 = max(0, Y0), min(H, Y0 + hh), max(0, X0), min(W, X0 + ww)
            if y1 <= y0 or x1 <= x0: continue
            al = a[y0 - Y0:y1 - Y0, x0 - X0:x1 - X0] * (xmap[y0 - Y0:y1 - Y0, x0 - X0:x1 - X0] <= lim)
            reg = img[y0:y1, x0:x1].astype(np.float32)
            al = al * ~main_bras(img[y0:y1, x0:x1])
            reg = reg * (1 - al[..., None]) + CRAIE * al[..., None]
            img[y0:y1, x0:x1] = np.clip(reg, 0, 255).astype(np.uint8)
        buf = img.tobytes(); faits += 1
    ecr.stdin.write(buf); n += 1
ecr.stdin.close(); ecr.wait()
print(f'{SOR} : {n} images, {faits} avec texte à la craie')
