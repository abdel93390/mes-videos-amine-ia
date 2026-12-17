#!/usr/bin/env python3
"""Vidéo des problèmes d'une pub (ou de plusieurs) face aux règles de l'élève :
une fiche au début (chaque règle OK / NON + ce qui ne va pas), puis chaque passage fautif
de la vidéo, avec la règle écrite en haut sur fond rouge (orange si « En plus » : liste de règles vide).
Le son de chaque passage est gardé. Rien n'est corrigé : c'est pour montrer à l'élève avant de corriger.
usage : python3 video_problemes.py problemes.json <dossier de sortie>
problemes.json : {"regles": {"1": "Décor de Noël", ...},
                  "videos": {"9": {"source": "finale.mp4",
                                   "fiche": {"1": "marché de Noël", "2": null, ...},   (null = OK)
                                   "passages": [[0, 1.9, [2, 3, 4], "Boîtes « Cozyhug »"], [14, null, 5, "fin"]]}}}
(fin null = jusqu'au bout). Sortie : Video_<n>_problemes.mp4 (1080x1920).
v1 (17/12/2026) : 11 pubs du châle Lovéa contrôlées sur 5 règles (décor de Noël, boîte, couleurs, autre marque, fin).
"""
import json, os, subprocess, sys
from PIL import Image, ImageDraw, ImageFont
FB = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'polices', 'Poppins-Bold.ttf')
CFG = json.load(open(sys.argv[1]))
R = {int(k): v for k, v in CFG['regles'].items()}
V = CFG['videos']
VW, VH, Y0 = 945, 1680, 240
ROUGE, VERT = (200, 30, 30), (25, 150, 60)
D = os.path.abspath(sys.argv[2]); os.makedirs(D, exist_ok=True)


def lignes(d, txt, f, larg):
    mots, res, cur = txt.split(), [], ''
    for m in mots:
        e = (cur + ' ' + m).strip()
        if d.textlength(e, font=f) > larg and cur: res.append(cur); cur = m
        else: cur = e
    return res + ([cur] if cur else [])


def centre(d, y, t, f, c):
    d.text(((1080 - d.textlength(t, font=f)) / 2, y), t, font=f, fill=c)


def fiche(num, f):
    im = Image.new('RGB', (1080, 1920), (245, 245, 245)); d = ImageDraw.Draw(im)
    centre(d, 170, 'Vidéo %s' % num, ImageFont.truetype(FB, 110), (20, 20, 20))
    centre(d, 310, 'Les 5 règles', ImageFont.truetype(FB, 54), (90, 90, 90))
    y = 450; f1, f2 = ImageFont.truetype(FB, 46), ImageFont.truetype(FB, 36)
    for r in range(1, 6):
        ok = f[r] is None
        d.rounded_rectangle((60, y, 1020, y + 230), 28, fill=(225, 245, 230) if ok else (252, 228, 228))
        d.text((95, y + 22), '%d. %s' % (r, R[r]), font=f1, fill=(20, 20, 20))
        d.text((95, y + 92), 'OK' if ok else 'NON', font=ImageFont.truetype(FB, 52), fill=VERT if ok else ROUGE)
        if not ok:
            for i, l in enumerate(lignes(d, f[r], f2, 760)[:2]):
                d.text((235, y + 96 + i * 48), l, font=f2, fill=(60, 60, 60))
        y += 260
    p = '%s/fiche_%s.png' % (D, num); im.save(p); return p


def fond(num, regles, detail, k):
    c = ROUGE if regles else (215, 120, 20)
    im = Image.new('RGB', (1080, 1920), c); d = ImageDraw.Draw(im)
    t = ('Règle %d · %s' % (regles[0], R[regles[0]])) if len(regles) == 1 else ('Règles ' + ', '.join(map(str, regles[:-1])) + ' et %d' % regles[-1]) if regles else 'En plus'
    f1, f2 = ImageFont.truetype(FB, 52 if len(t) < 34 else 44), ImageFont.truetype(FB, 34)
    centre(d, 18, t, f1, 'white')
    for i, l in enumerate(lignes(d, detail, f2, 1010)[:3]):
        centre(d, 92 + i * 44, l, f2, 'white')
    p = '%s/fond_%s_%d.png' % (D, num, k); im.save(p); return p


def duree(f):
    return float(subprocess.check_output(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', f]))


ENC = ['-c:v', 'libx264', '-crf', '18', '-preset', 'medium', '-pix_fmt', 'yuv420p', '-r', '30', '-c:a', 'aac', '-b:a', '192k', '-ar', '48000', '-ac', '2']
for num, v in V.items():
    f = {int(r): t for r, t in v['fiche'].items()}; passages = v['passages']; src = v['source']; morceaux = []
    o = '%s/m_%s_00.mp4' % (D, num)
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-loop', '1', '-framerate', '30', '-t', '4', '-i', fiche(num, f),
                    '-f', 'lavfi', '-t', '4', '-i', 'anullsrc=r=48000:cl=stereo', '-vf', 'format=yuv420p', '-shortest'] + ENC + [o],
                   check=True, stdin=subprocess.DEVNULL)
    morceaux.append(o)
    for k, (s, e, regles, detail) in enumerate(passages, 1):
        regles = [regles] if isinstance(regles, int) else regles
        e = (duree(src) - 0.04) if e is None else e
        dur = e - s; o = '%s/m_%s_%02d.mp4' % (D, num, k)
        fc = ('[0:v]scale=%d:%d:flags=lanczos,setsar=1,fps=30[v];[1:v][v]overlay=%d:%d,format=yuv420p[o];'
              '[0:a]aresample=48000,aformat=channel_layouts=stereo,afade=t=in:d=0.04,afade=t=out:st=%.3f:d=0.08[a]'
              % (VW, VH, (1080 - VW) // 2, Y0, dur - 0.08))
        subprocess.run(['ffmpeg', '-v', 'error', '-y', '-ss', '%.3f' % s, '-t', '%.3f' % dur, '-i', src,
                        '-loop', '1', '-framerate', '30', '-t', '%.3f' % dur, '-i', fond(num, regles, detail, k),
                        '-filter_complex', fc, '-map', '[o]', '-map', '[a]', '-t', '%.3f' % dur] + ENC + [o],
                       check=True, stdin=subprocess.DEVNULL)
        morceaux.append(o)
    lst = '%s/l_%s.txt' % (D, num)
    open(lst, 'w').write(''.join("file '%s'\n" % m for m in morceaux))
    sortie = '%s/Video_%s_problemes.mp4' % (D, num)
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'concat', '-safe', '0', '-i', lst, '-c', 'copy', '-movflags', '+faststart', sortie],
                   check=True, stdin=subprocess.DEVNULL)
    print(num, round(duree(sortie), 1), 's', flush=True)
