"""Carte de fin (1080x1920) : la dernière image de la vidéo floutée et assombrie, la photo du produit de l'élève,
l'offre, la garantie et un bouton qui bat. Ajoutée après la dernière image (durée finale <= 102 % de la source).
Usage : python3 carte_fin.py <derniere_image.png> <photo_produit.png> <sortie.mp4> [--duree 1.6] [--fps 30]
        [--offre "2 achetées + 1 offerte"] [--garantie "Satisfait ou remboursé 90 jours"] [--bouton "Commander"]
        [--couleur 216,27,96] [--recadre x0,y0,x1,y1 (zone de la photo à garder)]"""
import argparse, subprocess, math
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

p = argparse.ArgumentParser(); p.add_argument('fond'); p.add_argument('photo'); p.add_argument('sortie')
p.add_argument('--duree', type=float, default=1.6); p.add_argument('--fps', type=int, default=30)
p.add_argument('--offre', default='2 achetées + 1 offerte'); p.add_argument('--garantie', default='Satisfait ou remboursé 90 jours')
p.add_argument('--bouton', default='Commander'); p.add_argument('--couleur', default='216,27,96'); p.add_argument('--recadre', default='')
A = p.parse_args()
W, H = 1080, 1920; C = tuple(int(x) for x in A.couleur.split(','))
FB = '/usr/share/fonts/opentype/inter/Inter-ExtraBold.otf'; FS = '/usr/share/fonts/opentype/inter/Inter-Bold.otf'
fond0 = Image.open(A.fond).convert('RGB').resize((W, H))
fond = fond0.filter(ImageFilter.GaussianBlur(18))
fond = Image.blend(fond, Image.new('RGB', (W, H), (10, 10, 20)), 0.45)
ph = Image.open(A.photo).convert('RGB')
if A.recadre: ph = ph.crop(tuple(int(v) for v in A.recadre.split(',')))
pw = 600; ph = ph.resize((pw, round(ph.height * pw / ph.width)), Image.LANCZOS)
masque = Image.new('L', ph.size, 0); ImageDraw.Draw(masque).rounded_rectangle([0, 0, ph.width - 1, ph.height - 1], radius=48, fill=255)
ombre = Image.new('RGBA', (W, H), (0, 0, 0, 0)); px, py = (W - pw) // 2, 190
ImageDraw.Draw(ombre).rounded_rectangle([px + 10, py + 22, px + pw + 10, py + ph.height + 22], radius=48, fill=(0, 0, 0, 150))
ombre = ombre.filter(ImageFilter.GaussianBlur(22))


def texte_centre(d, y, t, f, fill, stroke=0, sf=(0, 0, 0)):
    d.text((W / 2, y), t, font=f, fill=fill, anchor='mm', stroke_width=stroke, stroke_fill=sf)


def ajuste(t, police, taille, largeur):
    f = ImageFont.truetype(police, taille)
    while f.getlength(t) > largeur and taille > 20: taille -= 2; f = ImageFont.truetype(police, taille)
    return f


fo = ajuste(A.offre, FB, 78, 920); fg = ajuste(A.garantie, FS, 50, 940); fbt = ajuste(A.bouton, FB, 70, 520)
n = round(A.duree * A.fps)
cmd = ['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(A.fps), '-i', '-',
       '-c:v', 'libx264', '-crf', '10', '-preset', 'veryfast', '-pix_fmt', 'yuv420p', A.sortie]
enc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
for k in range(n):
    t = k / A.fps
    a = min(1.0, t / 0.2)  # fondu d'entrée 0,2 s depuis la dernière image
    im = Image.blend(fond0, fond, a).convert('RGBA')
    calque = Image.new('RGBA', (W, H), (0, 0, 0, 0)); calque.alpha_composite(ombre)
    pcarte = Image.new('RGBA', ph.size, (0, 0, 0, 0)); pcarte.paste(ph, (0, 0), masque)
    e = 0.94 + 0.06 * min(1.0, t / 0.3)  # la photo grandit un peu à l'arrivée
    pc = pcarte.resize((round(ph.width * e), round(ph.height * e)), Image.LANCZOS)
    calque.alpha_composite(pc, ((W - pc.width) // 2, py + (ph.height - pc.height) // 2))
    d = ImageDraw.Draw(calque); yo = py + ph.height + 95
    # pastille de l'offre
    lo = fo.getlength(A.offre); d.rounded_rectangle([W / 2 - lo / 2 - 40, yo - 62, W / 2 + lo / 2 + 40, yo + 62], radius=62, fill=C + (255,))
    texte_centre(d, yo, A.offre, fo, (255, 255, 255))
    texte_centre(d, yo + 130, A.garantie, fg, (255, 255, 255), 3, (0, 0, 0))
    # bouton qui bat
    sc = 1 + 0.05 * math.sin(2 * math.pi * t / 0.8); bw, bh = 560 * sc, 130 * sc; yb = yo + 290
    d.rounded_rectangle([W / 2 - bw / 2, yb - bh / 2, W / 2 + bw / 2, yb + bh / 2], radius=bh / 2, fill=(255, 255, 255, 255), outline=C + (255,), width=6)
    texte_centre(d, yb, A.bouton, ImageFont.truetype(FB, round(fbt.size * sc)), C)
    calque.putalpha(Image.fromarray((np.asarray(calque.split()[3], np.float32) * a).astype(np.uint8)))
    im.alpha_composite(calque)
    enc.stdin.write(np.asarray(im.convert('RGB')).tobytes())
enc.stdin.close(); enc.wait()
print('écrit', A.sortie, n, 'images')
