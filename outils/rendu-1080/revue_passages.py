#!/usr/bin/env python3
"""Vidéo de contrôle : quelques passages d'une vidéo finie mis bout à bout, pour les revoir d'un coup.

Chaque passage passe en vitesse normale (avec le son), puis au ralenti x0,5 (sans son).
En haut : « 1/3 · titre » et le minutage du passage dans la vidéo, pour que l'élève puisse dire
« à 3:44.5 il y a un souci ». Sert par exemple à revoir tous les plans où le produit apparaît.

  python3 outils/rendu-1080/revue_passages.py finie.mp4 revue.mp4 \
      --passage "6630-6795:Le téléphone (page produit)" \
      --passage "3:53.5-4:00.8:Flacon sur le plan de travail, gélules" \
      --passage "9735-9991:Plan final, flacon posé" [--sans-ralenti]

Un passage : images « a-b » (numéros d'image, inclus) ou heures « m:ss.s-m:ss.s », puis « :titre ».
Pour trouver les passages produit : planche d'images toutes les 2 s de la vidéo (voir JOURNAL du 03/12).
"""
import argparse, os, re, subprocess, numpy as np
from PIL import Image, ImageDraw, ImageFont

POLICE = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'polices', 'Poppins-Bold.ttf')

def infos(src):
    r = subprocess.run(['ffprobe', '-v', 'error', '-select_streams', 'v:0', '-show_entries', 'stream=width,height,r_frame_rate',
                        '-of', 'csv=p=0', src], capture_output=True, text=True, check=True).stdout.strip().split(',')
    n, d = r[2].split('/')
    return int(r[0]), int(r[1]), float(n) / float(d)

def lire_temps(s, fps):
    if ':' in s:
        m, x = s.split(':'); return round((int(m) * 60 + float(x)) * fps)
    return int(s)

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('src'); ap.add_argument('sortie')
    ap.add_argument('--passage', action='append', required=True)
    ap.add_argument('--sans-ralenti', action='store_true')
    ap.add_argument('--crf', type=int, default=18)
    a = ap.parse_args()
    W, H, fps = infos(a.src)
    seg = []
    for p in a.passage:
        # « a-b:titre », a et b en images (6630) ou en heures (3:41.0)
        m = re.match(r'^(\d+:\d+(?:\.\d+)?|\d+)-(\d+:\d+(?:\.\d+)?|\d+)(?::(.*))?$', p.strip())
        if not m: ap.error(f'passage illisible : {p}')
        seg.append((lire_temps(m.group(1), fps), lire_temps(m.group(2), fps), (m.group(3) or '').strip()))
    e = W / 1080
    F1 = ImageFont.truetype(POLICE, int(42 * e)); F2 = ImageFont.truetype(POLICE, int(36 * e))
    def tc(n): s = n / fps; return f"{int(s // 60)}:{s % 60:04.1f}"
    def label(fr, titre, n, ralenti):
        im = Image.fromarray(fr); d = ImageDraw.Draw(im, 'RGBA')
        l2 = ("RALENTI x0,5  ·  " if ralenti else "") + f"à {tc(n)} dans la vidéo"
        w = max(d.textlength(titre, F1), d.textlength(l2, F2)) + 60 * e
        d.rounded_rectangle(((W - w) / 2, 28 * e, (W + w) / 2, 150 * e), 24 * e, fill=(0, 0, 0, 190))
        d.text((W / 2, 66 * e), titre, font=F1, fill=(255, 255, 255), anchor='mm')
        d.text((W / 2, 118 * e), l2, font=F2, fill=(255, 214, 0) if ralenti else (120, 230, 255), anchor='mm')
        return np.asarray(im)
    tmp = a.sortie + '.video.mkv'
    enc = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', f'{fps}', '-i', '-',
                            '-c:v', 'libx264', '-qp', '0', '-preset', 'ultrafast', '-pix_fmt', 'yuv444p', tmp], stdin=subprocess.PIPE)
    sons = []; total = 0; N = len(seg)
    for i, (d0, d1, titre) in enumerate(seg):
        titre = f"{i + 1}/{N} · {titre}" if titre else f"{i + 1}/{N}"
        r = subprocess.run(['ffmpeg', '-v', 'error', '-i', a.src, '-an', '-vf', f"select='between(n\\,{d0}\\,{d1})'", '-fps_mode', 'passthrough',
                            '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], capture_output=True).stdout
        I = np.frombuffer(r, np.uint8).reshape(-1, H, W, 3)
        assert len(I) == d1 - d0 + 1, f'passage {d0}-{d1} : {len(I)} images lues'
        for k, fr in enumerate(I): enc.stdin.write(label(fr, titre, d0 + k, False).tobytes())
        if not a.sans_ralenti:
            for k, fr in enumerate(I):
                x = label(fr, titre, d0 + k, True).tobytes(); enc.stdin.write(x); enc.stdin.write(x)
        n = len(I); sons.append((d0 / fps, n / fps, 0 if a.sans_ralenti else 2 * n / fps))
        total += n if a.sans_ralenti else 3 * n
        print(f'{titre} : images {d0}-{d1} ({tc(d0)}-{tc(d1)})', flush=True)
    enc.stdin.close(); enc.wait()
    fc, parts = [], []
    for i, (t0, d, ds) in enumerate(sons):
        fc.append(f"[0:a]atrim=start={t0:.6f}:duration={d:.6f},asetpts=PTS-STARTPTS[a{i}]"); parts.append(f"[a{i}]")
        if ds: fc.append(f"anullsrc=r=48000:cl=stereo,atrim=duration={ds:.6f}[s{i}]"); parts.append(f"[s{i}]")
    fc.append("".join(f"{p}aresample=48000,aformat=channel_layouts=stereo[b{k}];" for k, p in enumerate(parts)).rstrip(';'))
    fc.append("".join(f"[b{k}]" for k in range(len(parts))) + f"concat=n={len(parts)}:v=0:a=1[aout]")
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', a.src, '-i', tmp, '-filter_complex', ";".join(fc), '-map', '1:v', '-map', '[aout]',
                    '-c:v', 'libx264', '-crf', str(a.crf), '-preset', 'slow', '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '192k',
                    '-t', f"{total / fps:.6f}", '-movflags', '+faststart', a.sortie], check=True)
    os.remove(tmp)
    print(f'écrit : {a.sortie} | {total} images | {total / fps:.1f} s')

if __name__ == '__main__':
    main()
