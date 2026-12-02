"""Contrôle de la liste des passages AVANT de lancer MuseTalk (des heures de calcul) : chaque passage doit montrer UN seul plan,
où l'on voit la personne qui parle. Sinon la bouche d'un autre bouge sur sa voix, ou la bouche de celui qui parle se ferme.
Usage : python3 controle_passages.py <base_720.mp4> <passages.json> [--planches dossier]
  passages.json : [[plan, perso, x, y, a, b, [lignes]], ...]  (a, b = images ; x, y = visage de la personne qui parle en a)
Pour chaque passage, image par image, le visage est suivi comme dans MuseTalk (départ [x, y], puis le plus proche du précédent) et
sont signalés : coupe (changement de plan brusque), sombre (fondu au noir, image moyenne < 25), perdu (aucun visage), saut
(le visage suivi change de place ou de taille d'un coup = autre personne). Il faut 0 ligne signalée.
--planches : 1re, milieu et dernière image de chaque passage, nom du personnage et point rouge sur [x, y] : à regarder en entier.
MYBEET, 02/12/2026 : coupes à 24,6 (seuil 25 de la 1re détection), fondus au noir pris dans un seul plan -> la bouche du papi
bougeait sur la voix de la femme ; 13 passages oubliés parce que l'image du milieu du plan était noire."""
import argparse, subprocess, json, os, numpy as np, cv2
P = argparse.ArgumentParser(); P.add_argument('base'); P.add_argument('passages'); P.add_argument('--planches', default='')
A = P.parse_args(); PS = json.load(open(A.passages))
pr = subprocess.run(['ffprobe', '-v', 'error', '-select_streams', 'v', '-show_entries', 'stream=width,height', '-of', 'csv=p=0', A.base], capture_output=True, text=True).stdout.split(',')
W, H = int(pr[0]), int(pr[1])
det = cv2.FaceDetectorYN.create(os.path.expanduser('~/.cache/musetalk/face_detection_yunet_2023mar.onnx'), '', (W, H), 0.5, 0.3, 50)
cible = {n: k for k, p in enumerate(PS) for n in range(p[4], p[5] + 1)}
res = {k: {'coupe': [], 'sombre': [], 'perdu': [], 'saut': []} for k in range(len(PS))}
pos, vu, diffs = {}, {}, []
q = subprocess.Popen(['ffmpeg', '-v', 'error', '-i', A.base, '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-'], stdout=subprocess.PIPE)
prec_petit = None; n = -1; tw, th = 120, 213
montrer = {}  # image -> [(passage, rang)] : seules la 1re, celle du milieu et la dernière de chaque passage, gardées en miniature
for k, p in enumerate(PS):
    for j, m in enumerate((p[4], (p[4] + p[5]) // 2, p[5])): montrer.setdefault(m, []).append((k, j))
while True:
    b = q.stdout.read(W * H * 3)
    if len(b) < W * H * 3: break
    n += 1; im = np.frombuffer(b, np.uint8).reshape(H, W, 3)
    petit = cv2.resize(cv2.cvtColor(im, cv2.COLOR_BGR2GRAY), (90, 160), interpolation=cv2.INTER_AREA).astype(np.float32)
    d = float(np.abs(petit - prec_petit).mean()) if prec_petit is not None else 0.0; prec_petit = petit; diffs.append(d)
    if A.planches and n in montrer:
        for k, j in montrer[n]:
            p = PS[k]; t = im.copy()
            if j == 0: cv2.circle(t, (p[2], p[3]), max(8, W // 32), (0, 0, 255), -1)
            t = cv2.resize(t, (tw, th), interpolation=cv2.INTER_AREA)
            if j == 1: cv2.putText(t, f'{k} {p[1][:7]}', (2, 16), 0, 0.45, (0, 255, 255), 1)
            cv2.putText(t, str(n), (2, th - 6), 0, 0.4, (255, 255, 0), 1); vu[(k, j)] = t
    if n not in cible: continue
    k = cible[n]; p = PS[k]; r = res[k]
    if im.mean() < 25: r['sombre'].append(n)
    loc = np.median(diffs[-8:-1]) if len(diffs) > 2 else 0
    if n > p[4] and d > 12 and d > 4 * loc: r['coupe'].append(n)
    _, f = det.detect(im); px, py, pw = pos.get(k, (p[2], p[3], None))
    if f is None or not len(f): r['perdu'].append(n); continue
    c = min(f, key=lambda v: np.hypot(v[0] + v[2] / 2 - px, v[1] + v[3] / 2 - py)); cx, cy, w = c[0] + c[2] / 2, c[1] + c[3] / 2, c[2]
    if pw is not None and (np.hypot(cx - px, cy - py) > 0.5 * w or abs(w - pw) > 0.3 * w): r['saut'].append(n)
    pos[k] = (cx, cy, w)
mauvais = 0
for k, p in enumerate(PS):
    r = {a: v for a, v in res[k].items() if v}
    if r: mauvais += 1; print(f'À VOIR passage {k} {p[1]} {p[4]}-{p[5]} :', {a: (len(v), v[:5]) for a, v in r.items()})
print(f'{len(PS)} passages, {sum(p[5] - p[4] + 1 for p in PS)} images ; {mauvais} à voir')
if A.planches:
    os.makedirs(A.planches, exist_ok=True); rows = []
    for r0 in range(0, len(PS), 6):
        cells = []
        for k in range(r0, min(r0 + 6, len(PS))):
            cells += [vu[(k, 0)], vu[(k, 1)], vu[(k, 2)], np.full((th, 4, 3), 255, np.uint8)]
        row = np.hstack(cells); rows.append(np.pad(row, ((0, 2), (0, 6 * (3 * tw + 4) - row.shape[1]), (0, 0))))
    for i in range(0, len(rows), 5):
        cv2.imwrite(os.path.join(A.planches, f'passages_{i // 5}.jpg'), np.vstack(rows[i:i + 5]), [cv2.IMWRITE_JPEG_QUALITY, 85])
    print('planches :', A.planches)
