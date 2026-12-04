#!/usr/bin/env python3
"""Contrôle d'une version 3:4 / 4:5 faite avec version_3x4.py (à regarder AVANT le rendu).

  coupe  : pour chaque plan, ce qui est COUPÉ (bande du haut + bande du bas), en grand : visages, textes,
           produit, sous-titres placés ailleurs sautent aux yeux.
  plans  : images début / milieu / fin de quelques plans, cadre actuel en rouge, cadre essayé en vert.
  verif  : APRÈS le rendu, autour de chaque changement de cadre (coupes, glissements), vérifie que chaque image
           de la sortie est bien la source recadrée au bon endroit (aucune image ratée à la coupe).

  python3 controle_3x4.py coupe <source_9x16.mp4> <sortie_plans.json> planche_coupe.jpg
  python3 controle_3x4.py plans <source_9x16.mp4> <sortie_plans.json> planche_plans.jpg 35:480 60:100 124
  python3 controle_3x4.py verif <source_9x16.mp4> <sortie_plans.json> <sortie_3x4.mp4>
"""
import numpy as np
import json, subprocess, sys
from PIL import Image, ImageDraw


def image(src, t, w, h):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{t:.4f}", "-i", src, "-vf", f"scale={w}:{h}",
                          "-frames:v", "1", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True).stdout
    return Image.frombytes("RGB", (w, h), raw[:w * h * 3]) if len(raw) >= w * h * 3 else Image.new("RGB", (w, h))


def verif(src, pj, dst):
    J = json.load(open(pj)); W, ho = J["cadre"]; fps = J["fps"]
    cmds = [(0.0, J["plans"][0]["y"])]
    for l in open(pj.replace("_plans.json", "_sendcmd.txt")):
        t, _, _, y = l.strip().rstrip(";").split()
        cmds.append((float(t), int(y)))
    def y_de(n):
        return [y for t, y in cmds if t <= n / fps][-1]
    def lire(v, n0, k, h):
        raw = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{n0 / fps:.4f}", "-i", v, "-frames:v", str(k), "-vf",
                              "scale=270:-1,format=gray", "-f", "rawvideo", "-"], capture_output=True).stdout
        hh = int(h * 270 / W)
        return np.frombuffer(raw, np.uint8)[:k * hh * 270].reshape(-1, hh, 270).astype(int)
    faux = vus = 0
    for t, y in cmds[1:]:
        n = int(round(t * fps + 0.5))
        s, o = lire(src, n - 2, 4, 1920), lire(dst, n - 2, 4, ho)
        for j in range(min(len(s), len(o))):
            att = y_de(n - 2 + j)
            ecarts = {yy: np.abs(s[j, int(yy * 270 / W):int(yy * 270 / W) + o.shape[1]] - o[j]).mean()
                      for yy in sorted({att, y_de(n - 3), y})}
            vus += 1
            if min(ecarts, key=ecarts.get) != att and ecarts[att] > min(ecarts.values()) + 1:
                faux += 1
                print(f"image {n - 2 + j} : cadre attendu y={att}, écarts {ecarts}")
    print(f"{vus} images vérifiées autour des changements de cadre, {faux} fausses")


def main():
    if sys.argv[1] == "verif":
        return verif(*sys.argv[2:5])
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
