#!/usr/bin/env python3
"""Contrôle de près des zones où le texte a été effacé (Vmake ou effaceur) : SOURCE | NETTOYÉE côte à côte,
zone par zone, une image toutes les N secondes. Sert à voir les visages tachés et les restes d'émojis,
invisibles sur une planche en petit (14/12/2026 : 4 pubs sur 5 avaient un visage abîmé).

usage : python3 controle_zones.py <dossier> [pas=1.0] [sortie_dir]
  <dossier> contient src.mp4, clean_vmake.mp4 et vmake_zones.json (sortie de vmake.py, ou de vmake.py --existant).
  -> <sortie_dir>/zones_<nom du dossier>_<n>.jpg (pages d'environ 2400 px de haut)
À regarder : visages, mains, produit et étiquettes sous le texte ; petits restes d'émojis (cœur, 😍) à côté du texte."""
import json, os, subprocess, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont

D = sys.argv[1]
pas = float(sys.argv[2]) if len(sys.argv) > 2 else 1.0
O = sys.argv[3] if len(sys.argv) > 3 else D
os.makedirs(O, exist_ok=True)
nom = os.path.basename(os.path.normpath(D))


def info(f):
    s = subprocess.check_output(['ffprobe', '-v', 'error', '-select_streams', 'v', '-show_entries',
                                 'stream=width,height,r_frame_rate', '-of', 'csv=p=0', f]).decode().strip().split(',')
    n, d = s[2].split('/')
    return int(s[0]), int(s[1]), float(n) / float(d)


W, H, fps = info(os.path.join(D, 'src.mp4'))
Z = json.load(open(os.path.join(D, 'vmake_zones.json')))['zones']


def images(f):
    p = subprocess.Popen(['ffmpeg', '-v', 'error', '-i', f, '-vf', 'scale=%d:%d' % (W, H), '-f', 'rawvideo',
                          '-pix_fmt', 'rgb24', '-'], stdout=subprocess.PIPE)
    while True:
        b = p.stdout.read(W * H * 3)
        if len(b) < W * H * 3:
            p.kill()
            return
        yield np.frombuffer(b, np.uint8).reshape(H, W, 3)


F = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 20)
pas_i = max(1, round(pas * fps))
lignes = []
for i, (a, b) in enumerate(zip(images(os.path.join(D, 'src.mp4')), images(os.path.join(D, 'clean_vmake.mp4')))):
    if i % pas_i:
        continue
    morceaux = []
    for x0, y0, x1, y1 in Z.get(str(i), []):
        m = 20
        x0, y0, x1, y1 = max(0, x0 - m), max(0, y0 - m), min(W, x1 + m), min(H, y1 + m)
        e = min(1.0, 150 / max(1, y1 - y0))
        w, h = int((x1 - x0) * e), int((y1 - y0) * e)
        morceaux += [Image.fromarray(a[y0:y1, x0:x1]).resize((w, h)), Image.fromarray(b[y0:y1, x0:x1]).resize((w, h))]
    if not morceaux:
        continue
    hh = max(p.height for p in morceaux)
    r = Image.new('RGB', (sum(p.width + 8 for p in morceaux) + 80, hh + 6), 'white')
    ImageDraw.Draw(r).text((4, 4), '%.1f' % (i / fps), fill='red', font=F)
    x = 80
    for k, p in enumerate(morceaux):
        r.paste(p, (x, 0))
        x += p.width + (14 if k % 2 else 2)
    lignes.append(r)

pages, cur, hh = [], [], 0
for r in lignes:
    if hh + r.height > 2400 and cur:
        pages.append(cur); cur, hh = [], 0
    cur.append(r); hh += r.height
if cur:
    pages.append(cur)
for n, c in enumerate(pages):
    im = Image.new('RGB', (max(r.width for r in c), sum(r.height for r in c)), 'white')
    y = 0
    for r in c:
        im.paste(r, (0, y)); y += r.height
    f = os.path.join(O, 'zones_%s_%d.jpg' % (nom, n))
    im.save(f, quality=85)
    print(f, im.size)
