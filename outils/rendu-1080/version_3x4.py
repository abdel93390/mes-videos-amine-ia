#!/usr/bin/env python3
"""Version 3:4 (1080x1440) ou 4:5 (--format 4x5, 1080x1350) d'une vidéo verticale 9:16, en plein écran, sans fond flou.

Le cadre 3:4 est choisi PLAN PAR PLAN (il ne change qu'aux coupes, donc aucun mouvement visible) :
  - la bande des sous-titres incrustés est repérée seule et reste toujours dans le cadre ;
  - dans chaque plan, on garde la partie la plus riche en détails (visages, produit, textes),
    avec une nette préférence pour le haut (les têtes) ;
  - un plan qui gagne peu (< 8 %) garde le cadre commun de la vidéo, pour un rendu régulier.
Une seule compression (crf 17), son copié tel quel (niveau -14 LUFS gardé).

Usage :
  python3 version_3x4.py <entree.mp4> <sortie.mp4> [--apercu planche.jpg] [--bande Y1:Y2] [--marge 30]
                         [--fixe Y] [--crf 17] [--preset medium] [--analyse-seule]
  --bande  : bande des sous-titres en pixels de la source (sinon repérée seule ; vérifier dans la sortie)
  --fixe   : même cadre pour toute la vidéo (haut du cadre à Y px)
  --plans  : fichier JSON {"<n° de plan>": Y} pour corriger le cadre de quelques plans à la main (passe en dernier) ;
             {"<n°>": [Y_debut, Y_fin, t0, t1]} fait glisser le cadre entre t0 et t1 (s) : pour un enchaînement
             sans coupe (zoom, travelling), pendant un moment où il n'y a pas de sous-titre (sinon il bougerait) ;
             avec t0 = t1 : changement d'un coup à cette image (s'il y a toujours un sous-titre : le faire
             sur l'image où le sous-titre change, au moment où l'image bouge le plus)
  --apres  : filtre ffmpeg ajouté après le recadrage (ex. remettre une mention coupée avec drawtext)
Les sous-titres placés plus bas ou plus haut que d'habitude (boîte sombre + lettres blanches) sont repérés
seuls, 2 images par seconde, et le cadre du plan est déplacé pour les garder (--sans-boites pour couper ça).
"""
import argparse, json, os, subprocess, sys
import numpy as np

VERSION = "v2"


def sonde(chemin):
    out = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                          "stream=width,height,r_frame_rate,start_time", "-of", "json", chemin],
                         capture_output=True, text=True, check=True).stdout
    s = json.loads(out)["streams"][0]
    a, b = s["r_frame_rate"].split("/")
    return int(s["width"]), int(s["height"]), float(a) / float(b), float(s.get("start_time") or 0)


def lire_images(chemin, w, h, filtre=""):
    cmd = ["ffmpeg", "-v", "error", "-i", chemin, "-vf", f"{filtre}scale={w}:{h}:flags=area,format=gray",
           "-f", "rawvideo", "-"]
    p = subprocess.Popen(cmd, stdout=subprocess.PIPE, bufsize=1 << 24)
    n = w * h
    while True:
        buf = p.stdout.read(n)
        if len(buf) < n:
            break
        yield np.frombuffer(buf, np.uint8).reshape(h, w)
    p.wait()


def bande_sous_titres(chemin, W, H):
    """Rangées où du texte blanc revient le plus souvent (1 image par seconde, pleine taille)."""
    freq = np.zeros(H)
    nb = 0
    c0, c1 = int(W * 0.12), int(W * 0.88)
    for f in lire_images(chemin, W, H, "fps=1,"):
        blanc = (f[:, c0:c1] >= 238).sum(1)
        freq += blanc >= 10
        nb += 1
    freq /= max(nb, 1)
    lisse = np.convolve(freq, np.ones(9) / 9, mode="same")
    pic = int(lisse.argmax())
    seuil = max(0.08, lisse[pic] * 0.2)
    y0 = pic
    while y0 > 0 and lisse[y0 - 1] >= seuil:
        y0 -= 1
    y1 = pic
    while y1 < H - 1 and lisse[y1 + 1] >= seuil:
        y1 += 1
    return y0, y1, float(lisse[pic])


def boites_texte(chemin, W, H, fps_ech=2):
    """Boîtes de sous-titres (fond sombre neutre + lettres blanches) n'importe où dans l'image.
    Rend une liste (temps_s, haut, bas) : un sous-titre placé plus bas ou plus haut que d'habitude est ainsi gardé."""
    cmd = ["ffmpeg", "-v", "error", "-i", chemin, "-vf", f"fps={fps_ech}", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"]
    p = subprocess.Popen(cmd, stdout=subprocess.PIPE, bufsize=1 << 24)
    n = W * H * 3
    x0, x1 = int(W * 0.09), int(W * 0.91)
    res, k = [], 0
    while True:
        buf = p.stdout.read(n)
        if len(buf) < n:
            break
        f = np.frombuffer(buf, np.uint8).reshape(H, W, 3)[:, x0:x1]
        mx, mn = f.max(2), f.min(2)
        sombre = ((mx < 55) & ((mx.astype(np.int16) - mn) < 16)).sum(1)
        blanc = (mn > 215).sum(1)
        lignes = np.where(sombre >= W * 0.17)[0]
        if len(lignes):
            segs = [[lignes[0], lignes[0]]]
            for y in lignes[1:]:
                if y - segs[-1][1] <= 5:
                    segs[-1][1] = y
                else:
                    segs.append([y, y])
            for a, b in segs:
                if 35 <= b - a <= 260 and blanc[a:b + 1].sum() >= 150 and (blanc[a:b + 1] > 0).sum() >= 12:
                    res.append((k / fps_ech, int(a), int(b)))
        k += 1
    p.wait()
    return res


def analyse(chemin, W, H, q=4):
    w, h = W // q, H // q
    diffs, profils = [], []
    prev = None
    for f in lire_images(chemin, w, h):
        f = f.astype(np.int16)
        gx = np.abs(np.diff(f, axis=1)).sum(1)
        gy = np.zeros(h)
        gy[1:] = np.abs(np.diff(f, axis=0)).sum(1)
        profils.append((gx + gy).astype(np.float32))
        diffs.append(0.0 if prev is None else float(np.abs(f - prev).mean()))
        prev = f
    return np.array(diffs), np.array(profils)


def coupes(diffs, mini=8):
    n = len(diffs)
    debut = [0]
    for i in range(1, n):
        voisin = np.concatenate([diffs[max(1, i - 10):i], diffs[i + 1:i + 11]])
        med = float(np.median(voisin)) if len(voisin) else 0.0
        if diffs[i] > 14 and diffs[i] > 3.5 * med + 4 and i - debut[-1] >= mini:
            debut.append(i)
    return debut


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("entree")
    ap.add_argument("sortie")
    ap.add_argument("--apercu")
    ap.add_argument("--bande")
    ap.add_argument("--marge", type=int, default=30)
    ap.add_argument("--fixe", type=int)
    ap.add_argument("--plans")
    ap.add_argument("--format", default="3x4", choices=["3x4", "4x5"], help="3x4 = 1080x1440 (défaut), 4x5 = 1080x1350")
    ap.add_argument("--crf", type=int, default=17)
    ap.add_argument("--preset", default="medium")
    ap.add_argument("--analyse-seule", action="store_true")
    ap.add_argument("--sans-boites", action="store_true", help="ne pas chercher les sous-titres placés ailleurs")
    ap.add_argument("--apres", default="", help="filtre ffmpeg ajouté après le recadrage (ex. un drawtext)")
    a = ap.parse_args()

    W, H, fps, t0 = sonde(a.entree)
    ho = int(round(W * (4 / 3 if a.format == "3x4" else 5 / 4) / 2)) * 2
    if ho >= H:
        sys.exit(f"la vidéo ({W}x{H}) n'est pas plus haute que le format demandé : rien à recadrer en hauteur")
    q = 4

    if a.bande:
        b0, b1 = (int(v) for v in a.bande.split(":"))
        print(f"bande des sous-titres (donnée) : {b0}-{b1}")
    else:
        b0, b1, fr = bande_sous_titres(a.entree, W, H)
        print(f"bande des sous-titres repérée : {b0}-{b1} px (texte présent {fr:.0%} du temps)")
    lo = max(0, b1 + a.marge - ho)
    hi = min(H - ho, b0 - a.marge)
    if lo > hi:
        print(f"ATTENTION : bande trop haute pour tenir avec la marge ; cadre forcé à {lo}")
        hi = lo
    print(f"haut du cadre possible : {lo} à {hi} px (cadre {W}x{ho})")

    diffs, prof = analyse(a.entree, W, H, q)
    n = len(prof)
    hq, hoq = H // q, ho // q
    poids = 1.2 - 0.4 * np.arange(hq) / hq
    debuts = coupes(diffs)
    fins = debuts[1:] + [n]

    def meilleur(E):
        c = np.concatenate([[0], np.cumsum(E * poids)])
        cands = list(range(lo // q, hi // q + 1))
        scores = np.array([c[t + hoq] - c[t] for t in cands])
        return cands, scores

    cands, sg = meilleur(prof.mean(0))
    tg = cands[int(sg.argmax())]
    plans = []
    for k, (d, f) in enumerate(zip(debuts, fins)):
        cands, s = meilleur(prof[d:f].mean(0))
        tb = cands[int(s.argmax())]
        sg_here = s[cands.index(tg)]
        t = tb if s.max() > sg_here * 1.08 else tg
        y = int(min(max(t * q, lo), hi)) // 2 * 2
        if a.fixe is not None:
            y = a.fixe // 2 * 2
        plans.append({"plan": k, "debut": d, "fin": f, "y": y})
    if not a.sans_boites:
        boites = boites_texte(a.entree, W, H)
        for p in plans:
            dans = [(h, b) for t, h, b in boites if p["debut"] / fps <= t < p["fin"] / fps]
            if not dans:
                continue
            bas = max(b for h, b in dans) + 20 - ho
            haut = min(h for h, b in dans) - 20
            if bas > haut:
                print(f"  ATTENTION plan {p['plan']} : sous-titres de {min(h for h, b in dans)} à {max(b for h, b in dans)} px, trop étalés pour le cadre")
                continue
            y2 = min(max(p["y"], bas), haut, H - ho)
            y2 = max(y2, 0) // 2 * 2
            if y2 != p["y"]:
                print(f"  plan {p['plan']} : sous-titre placé ailleurs ({min(h for h, b in dans)}-{max(b for h, b in dans)} px) -> y={y2}")
                p["y"] = y2
    if a.plans:
        for k, y in json.load(open(a.plans)).items():
            if isinstance(y, list):  # [y_debut, y_fin, t0, t1] : le cadre glisse de y_debut à y_fin entre t0 et t1 (s)
                plans[int(k)]["y"] = int(y[0]) // 2 * 2
                plans[int(k)]["glisse"] = [int(y[1]) // 2 * 2, float(y[2]), float(y[3])]
            else:
                plans[int(k)]["y"] = int(y) // 2 * 2
                plans[int(k)].pop("glisse", None)
    print(f"{n} images, {len(plans)} plans, cadre commun y={min(max(tg * q, lo), hi)}")
    for p in plans:
        print(f"  plan {p['plan']:3d}  {p['debut'] / fps:7.2f}-{p['fin'] / fps:7.2f} s  y={p['y']}")
    base = os.path.splitext(a.sortie)[0]
    json.dump({"version": VERSION, "source": a.entree, "bande": [b0, b1], "cadre": [W, ho], "fps": fps,
               "plans": plans}, open(base + "_plans.json", "w"), indent=1)

    if a.apercu:
        apercu(a.entree, plans, W, H, ho, fps, a.apercu)
        print("aperçu :", a.apercu)
    if a.analyse_seule:
        return

    cmd_txt = base + "_sendcmd.txt"
    with open(cmd_txt, "w") as fh:
        for i, p in enumerate(plans):
            if i:
                fh.write(f"{t0 + (p['debut'] - 0.5) / fps:.4f} crop@c y {p['y']};\n")
            if "glisse" in p:  # une commande par image pendant le glissement
                y1, ga, gb = p["glisse"]
                na, nb = int(round(ga * fps)), int(round(gb * fps))
                if nb <= na:  # changement d'un coup, sur une seule image
                    fh.write(f"{t0 + (na - 0.5) / fps:.4f} crop@c y {y1};\n")
                    continue
                for n in range(na, nb + 1):
                    r = (n - na) / (nb - na)
                    r = r * r * (3 - 2 * r)
                    yy = int(round(p["y"] + (y1 - p["y"]) * r)) // 2 * 2
                    fh.write(f"{t0 + (n - 0.5) / fps:.4f} crop@c y {yy};\n")
    vf = f"sendcmd=f='{cmd_txt}',crop@c={W}:{ho}:0:{plans[0]['y']}" + (f",{a.apres}" if a.apres else "") + ",format=yuv420p"
    subprocess.run(["ffmpeg", "-v", "error", "-stats", "-y", "-i", a.entree, "-vf", vf, "-map", "0:v:0", "-map", "0:a?",
                    "-fps_mode", "passthrough", "-c:v", "libx264", "-crf", str(a.crf), "-preset", a.preset, "-profile:v", "high",
                    "-c:a", "copy", "-movflags", "+faststart", a.sortie], check=True)
    print("écrit :", a.sortie)


def apercu(chemin, plans, W, H, ho, fps, sortie):
    from PIL import Image, ImageDraw
    tw, th = 180, int(180 * H / W)
    milieux = [(p["debut"] + p["fin"]) // 2 for p in plans]
    sel = "+".join(f"eq(n\\,{m})" for m in milieux)
    cmd = ["ffmpeg", "-v", "error", "-i", chemin, "-vf", f"select='{sel}',scale={tw}:{th}",
           "-vsync", "0", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"]
    raw = subprocess.run(cmd, capture_output=True, check=True).stdout
    imgs = [Image.frombytes("RGB", (tw, th), raw[i * tw * th * 3:(i + 1) * tw * th * 3])
            for i in range(len(raw) // (tw * th * 3))]
    col = 10
    rangs = (len(imgs) + col - 1) // col
    planche = Image.new("RGB", (col * tw, rangs * (th + 16)), "black")
    k = tw / W
    for i, (im, p) in enumerate(zip(imgs, plans)):
        d = ImageDraw.Draw(im)
        d.rectangle([0, p["y"] * k, tw - 1, (p["y"] + ho) * k], outline=(255, 0, 0), width=2)
        x, y = (i % col) * tw, (i // col) * (th + 16)
        planche.paste(im, (x, y))
        ImageDraw.Draw(planche).text((x + 3, y + th + 2), f"{p['plan']} {p['debut'] / fps:.1f}s y={p['y']}",
                                     fill=(255, 255, 0))
    planche.save(sortie, quality=88)


if __name__ == "__main__":
    main()
