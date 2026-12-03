"""Pose des images refaites par IA (ex. Kie GPT Image 2, produit de l'élève à la place du concurrent) sur les plans d'une vidéo :
chaque image tenue sur sa partie du plan avec un zoom lent, fondu enchaîné entre deux images d'un même plan, badge possible.
Usage : python3 images_ia_sur_plans.py <entree.mp4> <sortie.mp4> <reglages.json>
reglages.json (numéros d'images = ceux de entree.mp4 ; chemins relatifs au fichier de réglages) :
{"fondu": 8, "plans": [
  {"cles": [{"photo": "sorties/kie_14170.png", "images": [0, 69], "zoom": [1.0, 1.06], "centre": [0.3, 0.45]},
            {"photo": "sorties/kie_14210.png", "images": [70, 109], "zoom": [1.0, 1.25], "centre": [0.3, 0.4]}]},
  {"cles": [{"photo": "sorties/kie_14600.png", "images": [465, 504], "zoom": [1.0, 1.5], "centre": [0.5, 0.6]}],
   "badge": {"texte": "2+1 OFFERTE", "y": [0.898, 0.964]}}]}
- zoom : de zoom[0] à zoom[1] pendant la partie de l'image ; centre : point de l'image (fractions) vers lequel on zoome.
- fondu : nombre d'images du fondu entre deux clés qui se suivent (moitié avant, moitié après la limite).
- couleur (dans une clé, facultatif) : [image de référence de la vidéo d'origine] -> moyenne et contraste de l'image IA recalés dessus.
- Les images hors des plans sont recopiées telles quelles. Sortie SANS PERTE (étape intermédiaire), son gardé."""
import sys, os, json, subprocess, numpy as np
from PIL import Image, ImageDraw, ImageFont
sys.path.insert(0, '/home/user/amine-monteur-video-ia/amine/scripts')
from common import lire_images, probe, FF
E, S, R = sys.argv[1:4]; C = json.load(open(R)); base = os.path.dirname(os.path.abspath(R))
P = probe(E); W, H, fps = P['largeur'], P['hauteur'], P['fps']; FD = C.get('fondu', 8)
FONT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'polices', 'Poppins-Bold.ttf'); cache = {}

def photo(cle):
    f = cle['photo']
    if f not in cache:
        im = np.asarray(Image.open(os.path.join(base, f)).convert('RGB'), np.float32)
        if cle.get('couleur'):  # recaler couleur et contraste sur l'image d'origine (même plan)
            ref = np.asarray(Image.open(os.path.join(base, cle['couleur'])).convert('RGB').resize((im.shape[1], im.shape[0])), np.float32)
            im = (im - im.mean((0, 1))) / (im.std((0, 1)) + 1e-3) * ref.std((0, 1)) + ref.mean((0, 1))
        cache[f] = Image.fromarray(np.clip(im, 0, 255).astype(np.uint8))
    return cache[f]

def cadre(cle, n):
    img = photo(cle); a, b = cle['images']; t = min(1, max(0, (n - a) / max(1, b - a))); z0, z1 = cle.get('zoom', [1, 1]); z = z0 + (z1 - z0) * t
    w0, h0 = img.size; s = min(w0 / W, h0 / H); cw, ch = W * s / z, H * s / z  # morceau au format de la vidéo
    cx, cy = cle.get('centre', [0.5, 0.5]); x0 = min(max(cx * w0 - cw / 2, 0), w0 - cw); y0 = min(max(cy * h0 - ch / 2, 0), h0 - ch)
    return np.asarray(img.resize((W, H), Image.LANCZOS, box=(x0, y0, x0 + cw, y0 + ch)), np.float32)

def badge(im, b):
    im = Image.fromarray(im); y0, y1 = int(b['y'][0] * H), int(b['y'][1] * H); f = ImageFont.truetype(FONT, int((y1 - y0) * 0.40))
    d = ImageDraw.Draw(im); tw = f.getlength(b['texte']); m = (y1 - y0) * 0.43
    d.rounded_rectangle([W / 2 - tw / 2 - m, y0, W / 2 + tw / 2 + m, y1], radius=(y1 - y0) // 2, fill=tuple(b.get('couleur', [251, 212, 12])))
    d.text((W / 2, (y0 + y1) / 2 + (y1 - y0) * 0.03), b['texte'], font=f, fill=(26, 26, 26), anchor='mm'); return np.asarray(im)

def rend(pl, n):
    cles = pl['cles']; out = None
    for i, c in enumerate(cles):
        a, b = c['images']
        if a <= n <= b: out = cadre(c, n); k = i; break
    if out is None: return None
    a, b = cles[k]['images']; h = FD / 2
    if k + 1 < len(cles) and n > b - h:  # fin de la partie : fondu vers la clé suivante (prolongée à rebours)
        al = (n - (b - h)) / FD; out = out * (1 - al) + cadre(cles[k + 1], n) * al
    if k > 0 and n < a + h:  # début de la partie : fondu depuis la clé précédente (prolongée)
        al = ((a + h) - n) / FD; out = out * (1 - al) + cadre(cles[k - 1], n) * al
    out = np.clip(out, 0, 255).astype(np.uint8)
    return badge(out, pl['badge']) if pl.get('badge') else out

wr = subprocess.Popen([FF, '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(fps), '-i', '-', '-i', E,
                       '-map', '0:v', '-map', '1:a?', '-c:v', 'libx264', '-qp', '0', '-preset', 'ultrafast', '-pix_fmt', 'yuv444p', '-c:a', 'copy', S],
                      stdin=subprocess.PIPE)
nb = 0
for n, im in enumerate(lire_images(E)):
    for pl in C['plans']:
        r = rend(pl, n)
        if r is not None: im = r; nb += 1; break
    wr.stdin.write(np.ascontiguousarray(im).tobytes())
wr.stdin.close(); wr.wait(); print('écrit :', S, '-', nb, 'images remplacées')
