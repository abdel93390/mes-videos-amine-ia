#!/usr/bin/env python3
"""Coins de l'étiquette image par image, mesurés sur le rose du pot (pot qui bouge vite / flou : le suivi d'etiquette_en_main décroche).
Sortie JSON {image: [8 coins]} pour etiquette_en_main.py --coins-images (coins : haut gauche, haut droit, bas droit, bas gauche).
usage : ~/.cache/sr/env/bin/python coins_rose.py video.mp4 sortie.json --images 0-27 --zone x0,y0,x1,y1 [--origine X0,Y0]
          [--flou 9-13] [--proportions 0:1.12,12:1.12,21:1.31] [--planche controle.jpg]
- zone : où le pot peut être (repère de la vidéo) ; origine : coin du cadre réduit donné ensuite à etiquette_en_main (coins décalés)
- flou : images où largeur et inclinaison mesurées ne comptent pas (pot flou qui tourne) : reprises du lissage des voisines
- proportions : hauteur/largeur de l'étiquette posée, par image (interpolée) ; la hauteur part du haut du rose mesuré
Méthode : rose (teinte 150-180, saturé, clair) -> plus grande tache -> rectangle minimal -> centre, largeur, inclinaison du pot,
lissés dans le temps (polynôme sur 5 à 9 images). MB1470 4:04, 03/12/2026."""
import subprocess, json, argparse, numpy as np, cv2
p = argparse.ArgumentParser(); p.add_argument('video'); p.add_argument('sortie')
p.add_argument('--images', required=True); p.add_argument('--zone', required=True); p.add_argument('--origine', default='0,0')
p.add_argument('--flou', default=''); p.add_argument('--proportions', default='0:1.12'); p.add_argument('--planche', default='')
A = p.parse_args(); n0, n1 = map(int, A.images.split('-')); X0, Y0 = map(int, A.origine.split(',')); zone = tuple(map(int, A.zone.split(',')))
w_, h_ = map(int, subprocess.run(['ffprobe', '-v', 'error', '-select_streams', 'v', '-show_entries', 'stream=width,height', '-of', 'csv=p=0', A.video],
                                 capture_output=True, text=True).stdout.strip().split(','))
raw = subprocess.run(['ffmpeg', '-nostdin', '-v', 'error', '-i', A.video, '-vf', f"select='between(n\\,{n0}\\,{n1})'", '-vsync', '0', '-f', 'rawvideo',
                      '-pix_fmt', 'rgb24', '-'], capture_output=True).stdout
C = np.frombuffer(raw, np.uint8).reshape(-1, h_, w_, 3); N = len(C)


def rose(fr):
    x0, y0, x1, y1 = zone; hsv = cv2.cvtColor(np.ascontiguousarray(fr), cv2.COLOR_RGB2HSV)
    h, s, v = [hsv[..., i].astype(int) for i in range(3)]
    m = (((h >= 150) | (h <= 2)) & (s > 60) & (v > 150)).astype(np.uint8); z = np.zeros_like(m); z[y0:y1, x0:x1] = m[y0:y1, x0:x1]
    z = cv2.morphologyEx(z, cv2.MORPH_CLOSE, np.ones((11, 11), np.uint8)); n, lb, st, _ = cv2.connectedComponentsWithStats(z)
    return lb == 1 + np.argmax(st[1:, cv2.CC_STAT_AREA])


M = []
for fr in C:
    ys, xs = np.where(rose(fr)); (cx, cy), (a, b), ang = cv2.minAreaRect(np.stack([xs, ys], 1).astype(np.float32))
    th = np.radians(ang); u = np.array([np.cos(th), np.sin(th)]); v = np.array([-np.sin(th), np.cos(th)])
    if abs(u[1]) > abs(v[1]): u, v, a, b = v, u, b, a  # v = axe du pot (le côté le plus vertical)
    if v[1] < 0: v = -v
    M.append([cx, cy, a, np.degrees(np.arctan2(v[0], v[1]))])
M = np.array(M); t = np.arange(N, dtype=float)


def lisse(y, ok, deg, w):
    o = np.zeros_like(y)
    for i in range(N):
        s = [j for j in range(max(0, i - w), min(N, i + w + 1)) if ok[j]]
        o[i] = np.polyval(np.polyfit(t[s] - i, y[s], min(deg, len(s) - 1)), 0)
    return o


ok = np.ones(N, bool)
if A.flou:
    f0, f1 = map(int, A.flou.split('-')); ok[max(0, f0 - n0):f1 - n0 + 1] = False
cx, cy = lisse(M[:, 0], np.ones(N, bool), 2, 2), lisse(M[:, 1], np.ones(N, bool), 2, 2)
w, tilt = lisse(M[:, 2], ok, 1, 4), lisse(M[:, 3], ok, 2, 4)
kp = sorted((int(k) - n0, float(v)) for k, v in (e.split(':') for e in A.proportions.split(',')))
asp = np.interp(t, [k for k, _ in kp], [v for _, v in kp]); a0 = asp[0]
Q = {}
for i in range(N):
    th = np.radians(tilt[i]); v = np.array([np.sin(th), np.cos(th)]); u = np.array([np.cos(th), -np.sin(th)])
    top = np.array([cx[i], cy[i]]) - v * w[i] * a0 / 2; hg = w[i] * asp[i]
    q = [top - u * w[i] / 2, top + u * w[i] / 2, top + u * w[i] / 2 + v * hg, top - u * w[i] / 2 + v * hg]
    Q[n0 + i] = [round(float(pt[k] - (X0 if k == 0 else Y0)), 2) for pt in q for k in (0, 1)]
json.dump(Q, open(A.sortie, 'w')); print(f'{N} images -> {A.sortie}')
if A.planche:
    tiles = []
    for i in np.linspace(0, N - 1, min(N, 10)).astype(int):
        im = cv2.cvtColor(np.ascontiguousarray(C[i]), cv2.COLOR_RGB2BGR); q = (np.array(Q[n0 + i]).reshape(4, 2) + [X0, Y0]).astype(np.int32)
        cv2.polylines(im, [q], True, (0, 255, 0), 1); c = q.mean(0).astype(int); r = int(max(w) * 1.4)
        cr = cv2.resize(im[max(0, c[1] - r):c[1] + r, max(0, c[0] - r):c[0] + r], (240, 240))
        cv2.putText(cr, str(n0 + i), (5, 22), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 255), 2); tiles.append(cr)
    while len(tiles) % 5: tiles.append(np.zeros_like(tiles[0]))
    cv2.imwrite(A.planche, np.concatenate([np.concatenate(tiles[k:k + 5], 1) for k in range(0, len(tiles), 5)], 0))
