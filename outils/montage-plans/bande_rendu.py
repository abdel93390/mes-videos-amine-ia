#!/usr/bin/env python3
"""Planche d'une BANDE de la vidéo finie (là où était le texte effacé), une image toutes les N secondes, en grand
(0,6 x). Les visages tachés et restes d'émojis s'y voient ; sur une planche de l'image entière en petit, non.

usage : python3 bande_rendu.py <video.mp4> <y0> <y1> [pas=0.5] [sortie.jpg] [t0] [t1]
  y0, y1 : haut et bas de la bande en pixels de la vidéo finie (1080x1920 : texte du haut ≈ 150-900).
  Couper en 2 ou 3 morceaux (t0, t1) pour une vidéo de plus de 12 s : planche lisible."""
import subprocess, sys
from PIL import Image, ImageDraw, ImageFont

f, y0, y1 = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
pas = float(sys.argv[4]) if len(sys.argv) > 4 else 0.5
out = sys.argv[5] if len(sys.argv) > 5 else f.rsplit('.', 1)[0] + '_bande.jpg'
t0 = float(sys.argv[6]) if len(sys.argv) > 6 else 0
t1 = float(sys.argv[7]) if len(sys.argv) > 7 else 1e9
W = int(subprocess.check_output(['ffprobe', '-v', 'error', '-select_streams', 'v', '-show_entries', 'stream=width',
                                 '-of', 'csv=p=0', f]).decode().strip())
sc = 0.6
h, w = int((y1 - y0) * sc), int(W * sc)
p = subprocess.Popen(['ffmpeg', '-v', 'error', '-i', f, '-vf', 'fps=1/%s,crop=%d:%d:0:%d,scale=%d:%d' % (pas, W, y1 - y0, y0, w, h),
                      '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], stdout=subprocess.PIPE)
F = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 22)
ims, i = [], 0
while True:
    b = p.stdout.read(w * h * 3)
    if len(b) < w * h * 3:
        break
    t = i * pas; i += 1
    if t < t0 or t > t1:
        continue
    im = Image.frombytes('RGB', (w, h), b)
    ImageDraw.Draw(im).text((6, 6), '%.1f' % t, fill='red', font=F, stroke_width=2, stroke_fill='white')
    ims.append(im)
c = 3
r = (len(ims) + c - 1) // c
o = Image.new('RGB', (c * (w + 6), r * (h + 6)), 'white')
for k, im in enumerate(ims):
    o.paste(im, ((k % c) * (w + 6), (k // c) * (h + 6)))
o.save(out, quality=88)
print(out, o.size)
