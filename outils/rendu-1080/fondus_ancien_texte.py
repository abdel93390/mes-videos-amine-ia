"""Images de FONDU où l'ancien texte (langue d'origine) se voit 1 à 4 images, dans une vidéo finie : cartes qui apparaissent
en fondu, barre de recherche qui disparaît en rétrécissant. Le texte traduit n'avait été posé que sur les images pleines.
Écrit chaque image corrigée en entier (fNNNNN.png) dans <dossier>, plus apercu.jpg (avant | après), à donner ensuite à
repasser_en_hd.py --remplacer-finie <dossier> (ou à poser avec remplacer_images.py).

Usage :
  python3 fondus_ancien_texte.py finie.mp4 dossier --carte 2567:2570:2566 --carte 2977,2978:2980:2976 \
      --barre 2660-2663:2659:2665 --barre-y 900,1040
  --carte images:pleine:fond  images à corriger, 1re image où la carte traduite est pleine, dernière image sans la carte.
     Rectangle de la carte = sa couleur (blanche ou rouge) sur l'image pleine, là où elle n'était pas sur l'image sans carte
     (les autres cartes déjà là et la tête qui bouge derrière ne comptent pas). Image = fond x (1 - a) + carte x a,
     a = opacité mesurée sur l'image d'origine. Si un reste pâle apparaît, prendre un fond plus tôt (2567 : 2566 -> 2562 testé).
  --barre images:pleine:fond  barre de recherche qui disparaît en rétrécissant autour de son centre : bords retrouvés sur chaque
     image (pente de la luminosité), barre traduite pleine mise à cette taille (forme aux bouts ronds), même opacité.
  --barre-y y0,y1 : bande où chercher la barre (haut dans la 1re moitié, bas dans la 2de).
Toujours regarder apercu.jpg avant de s'en servir (MYBEET, 02/12/2026 : 19 images, 85-100 s)."""
import argparse, subprocess, os, numpy as np, cv2
P = argparse.ArgumentParser(); P.add_argument('finie'); P.add_argument('dossier')
P.add_argument('--carte', action='append', default=[]); P.add_argument('--barre', action='append', default=[])
P.add_argument('--barre-y', default='900,1040'); A = P.parse_args(); os.makedirs(A.dossier, exist_ok=True)
def images(t):
    out = []
    for p in t.split(','):
        a, _, b = p.partition('-'); out += list(range(int(a), int(b or a) + 1))
    return out
def cas(v):
    i, p, f = v.split(':'); return images(i), int(p), int(f)
CARTES = [cas(v) for v in A.carte]; BARRES = [cas(v) for v in A.barre]
pr = subprocess.run(['ffprobe', '-v', 'error', '-select_streams', 'v', '-show_entries', 'stream=width,height', '-of', 'csv=p=0', A.finie], capture_output=True, text=True).stdout.split(',')
W, H = int(pr[0]), int(pr[1])
tous = sorted({n for c in CARTES + BARRES for n in c[0] + [c[1], c[2]]})
s = '+'.join(f'eq(n\\,{n})' for n in tous)
b = subprocess.run(['ffmpeg', '-v', 'error', '-i', A.finie, '-vf', f"select='{s}'", '-vsync', '0', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], capture_output=True).stdout
F = dict(zip(tous, np.frombuffer(b, np.uint8).reshape(-1, H, W, 3).astype(np.float32)))
LUM = np.array([0.299, 0.587, 0.114], np.float32)
def plus_grande(m):
    k, lab, st, _ = cv2.connectedComponentsWithStats(m.astype(np.uint8))
    if k < 2: return None
    return st[1 + int(np.argmax(st[1:, 4]))]
def ecrire(n, out):
    cv2.imwrite(os.path.join(A.dossier, f'f{n:05d}.png'), cv2.cvtColor((np.clip(out, 0, 255) + 0.5).astype(np.uint8), cv2.COLOR_RGB2BGR))
prev = []
def apercu(n, x0, y0, x1, y1, avant, apres, a):
    p = np.hstack([avant[y0:y1, x0:x1], np.full((y1 - y0, 8, 3), 255, np.float32), apres[y0:y1, x0:x1]]).astype(np.uint8)
    p = cv2.resize(p, None, fx=0.6, fy=0.6); cv2.putText(p, f'{n} a={a:.2f}', (4, 20), 0, 0.6, (255, 255, 0), 2); prev.append(p)
for ns, src, bg in CARTES:
    c = F[src]; l = c @ LUM; sat = c.max(-1) - c.min(-1)
    m = ((l > 200) & (sat < 40)) | ((c[..., 0] > 150) & (c[..., 1] < 90) & (c[..., 2] < 130))
    m &= np.abs(F[src] - F[bg]).max(-1) > 35
    m = cv2.morphologyEx(m.astype(np.uint8), cv2.MORPH_CLOSE, np.ones((25, 25), np.uint8))
    m = cv2.morphologyEx(m, cv2.MORPH_OPEN, np.ones((31, 31), np.uint8))
    st = plus_grande(m)
    if st is None: print(f'carte {ns} : pas trouvée'); continue
    x, y, w, h, ar = st
    x0, y0, x1, y1 = max(0, x - 6), max(0, y - 6), min(W, x + w + 6), min(H, y + h + 6)
    for n in ns:
        q = (F[src] - F[bg])[y0:y1, x0:x1]; r = (F[n] - F[bg])[y0:y1, x0:x1]; ok = np.abs(q) > 60
        a = float(np.clip(np.median(r[ok] / q[ok]), 0, 1)) if ok.sum() > 50 else 0.0
        out = F[n].copy(); out[y0:y1, x0:x1] = F[bg][y0:y1, x0:x1] * (1 - a) + F[src][y0:y1, x0:x1] * a
        ecrire(n, out); print(f'carte {n} : rectangle {x0},{y0},{x1},{y1} (plein {ar / (w * h):.2f}), opacité {a:.2f}')
        apercu(n, x0, y0, x1, y1, F[n], out, a)
BY0, BY1 = map(int, A.barre_y.split(',')); BM = (BY0 + BY1) // 2
def bords(l):
    r = np.percentile(l[:, int(W * 0.55):int(W * 0.88)], 80, axis=1); d = np.diff(r)
    haut = BY0 + int(np.argmax(d[BY0:BM])) + 1; bas = BM + int(np.argmin(d[BM:BY1]))
    m = (haut + bas) // 2; c = np.percentile(l[m - 8:m + 8], 80, axis=0); dc = np.diff(c)
    g0, g1, d0, d1 = int(W * 0.03), int(W * 0.15), int(W * 0.85), int(W * 0.97)
    return haut, bas, g0 + int(np.argmax(dc[g0:g1])) + 1, d0 + int(np.argmin(dc[d0:d1]))
def gelule(h, w):
    m = np.zeros((h, w), np.uint8); r = h // 2
    cv2.rectangle(m, (r, 0), (w - 1 - r, h - 1), 1, -1); cv2.circle(m, (r, r), r, 1, -1); cv2.circle(m, (w - 1 - r, h - 1 - r), r, 1, -1)
    return cv2.GaussianBlur(m.astype(np.float32), (0, 0), 0.8)
for ns, plein, bg in BARRES:
    h0, b0, g0, d0 = bords(F[plein] @ LUM); c0 = (h0 + b0) / 2
    barre_fr = F[plein][h0:b0 + 1, g0:d0 + 1]; blanc = float(np.percentile(barre_fr @ LUM, 90))
    print(f'barre pleine {plein} : y {h0}-{b0}, x {g0}-{d0}')
    for n in ns:
        _, bas, _, _ = bords(F[n] @ LUM)
        y0 = int(round(2 * c0 - bas)); y1 = bas + 1; x0, x1 = g0, d0 + 1   # la barre rétrécit autour de son centre ; son bas est net
        hh, ww = y1 - y0, x1 - x0
        if hh < 10: print(f'barre {n} : trop petite, laissée'); continue
        fr = cv2.resize(barre_fr, (ww, hh), interpolation=cv2.INTER_AREA); fo = gelule(hh, ww)[..., None]
        nb_ = F[n][y0:y1, x0:x1]; gb = F[bg][y0:y1, x0:x1]
        ln, lg = nb_ @ LUM, gb @ LUM; inter = fo[..., 0] > 0.99
        clair = inter & (ln >= np.percentile(ln[inter], 60)) & (np.abs(blanc - lg) > 60)
        a = float(np.clip(np.median((ln[clair] - lg[clair]) / (blanc - lg[clair])), 0, 1)) if clair.sum() > 50 else 0.0
        out = F[n].copy(); out[y0:y1, x0:x1] = (gb * (1 - a) + fr * a) * fo + nb_ * (1 - fo)
        ecrire(n, out); print(f'barre {n} : y {y0}-{y1 - 1} (hauteur {hh}), opacité {a:.2f}')
        apercu(n, max(0, x0 - 20), max(0, y0 - 40), min(W, x1 + 20), min(H, y1 + 40), F[n], out, a)
if prev:
    L = max(p.shape[1] for p in prev); prev = [np.pad(p, ((0, 6), (0, L - p.shape[1]), (0, 0))) for p in prev]
    cv2.imwrite(os.path.join(A.dossier, 'apercu.jpg'), cv2.cvtColor(np.vstack(prev), cv2.COLOR_RGB2BGR), [cv2.IMWRITE_JPEG_QUALITY, 88])
    print('aperçu :', os.path.join(A.dossier, 'apercu.jpg'))
