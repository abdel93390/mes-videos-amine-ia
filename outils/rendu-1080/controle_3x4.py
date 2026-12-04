#!/usr/bin/env python3
"""Contrôle d'une version 3:4 / 4:5 faite avec version_3x4.py (à regarder AVANT le rendu).

  coupe  : pour chaque plan, ce qui est COUPÉ (bande du haut + bande du bas), en grand : visages, textes,
           produit, sous-titres placés ailleurs sautent aux yeux.
  plans  : images début / milieu / fin de quelques plans, cadre actuel en rouge, cadre essayé en vert.

  python3 controle_3x4.py coupe <source_9x16.mp4> <sortie_plans.json> planche_coupe.jpg
  python3 controle_3x4.py plans <source_9x16.mp4> <sortie_plans.json> planche_plans.jpg 35:480 60:100 124
"""
import json, subprocess, sys
from PIL import Image, ImageDraw


def image(src, t, w, h):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{t:.4f}", "-i", src, "-vf", f"scale={w}:{h}",
                          "-frames:v", "1", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True).stdout
    return Image.frombytes("RGB", (w, h), raw[:w * h * 3]) if len(raw) >= w * h * 3 else Image.new("RGB", (w, h))


def main():
    mode, src, pj, out = sys.argv[1:5]
    J = json.load(open(pj))
    W, ho = J["cadre"]
    fps, P = J["fps"], J["plans"]
    H = int(subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=height",
                            "-of", "csv=p=0", src], capture_output=True, text=True).stdout.strip())
    tiles = []
    if mode == "coupe":
        tw = 360; k = tw / W; th = int(H * k)
        for p in P:
            im = image(src, (p["debut"] + p["fin"]) / 2 / fps, tw, th)
            y0, y1 = int(p["y"] * k), int((p["y"] + ho) * k)
            top, bot = im.crop((0, 0, tw, max(y0, 1))), im.crop((0, y1, tw, th))
            t = Image.new("RGB", (tw, top.height + bot.height + 20), (255, 0, 0))
            t.paste(top, (0, 14)); t.paste(bot, (0, 20 + top.height))
            ImageDraw.Draw(t).text((3, 1), f"{p['plan']} {p['debut'] / fps:.1f}s y={p['y']}", fill=(255, 255, 0))
            tiles.append(t)
        col = 8
    else:
        tw = 300; k = tw / W; th = int(H * k)
        for a in sys.argv[5:]:
            i, _, alt = a.partition(":"); p = P[int(i)]
            for n in (p["debut"] + 1, (p["debut"] + p["fin"]) // 2, p["fin"] - 2):
                im = image(src, n / fps, tw, th); d = ImageDraw.Draw(im)
                d.rectangle([0, p["y"] * k, tw - 1, (p["y"] + ho) * k], outline=(255, 0, 0), width=2)
                if alt:
                    d.rectangle([3, int(alt) * k, tw - 4, (int(alt) + ho) * k], outline=(0, 255, 0), width=2)
                d.text((4, 4), f"plan {i} {n / fps:.1f}s y={p['y']}", fill=(255, 255, 0))
                tiles.append(im)
        col = 9
    hmax = max(t.height for t in tiles)
    rows = (len(tiles) + col - 1) // col
    pl = Image.new("RGB", (col * (tw + 4), rows * (hmax + 4)))
    for z, t in enumerate(tiles):
        pl.paste(t, ((z % col) * (tw + 4), (z // col) * (hmax + 4)))
    pl.save(out, quality=85)
    print(out, pl.size)


if __name__ == "__main__":
    main()
