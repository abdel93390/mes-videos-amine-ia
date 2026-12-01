"""Titres incrustés qui apparaissent en FONDU (« DZIEŃ 30 » polonais visible quelques images avant « JOUR 30 ») dans une vidéo FINIE.
Pour chaque titre : le texte français net (image de référence) est découpé, le titre polonais des premières images est effacé
(fond reconstruit) et remplacé par le titre français au même niveau de fondu ; ensuite, les petits restes (points autour des lettres)
sont effacés tant que le titre reste affiché. Cas MYBEET (01/12/2026) : DZIEŃ 14 / 30 / 60.
Usage : python3 titre_fondu.py entree.mp4 sortie.mp4 titres.json [--apercu dossier]
titres.json : [{"boite":[x0,y0,x1,y1], "ref": <image où le titre français est net et entier>, "de": <1re image à regarder>, "a": <dernière image du titre>}]
Les images entre « de » et la 1re image où le titre français est en place sont refaites ; « de » peut être un peu avant le fondu."""
import sys, os, json, argparse, subprocess, numpy as np, cv2

p = argparse.ArgumentParser(); p.add_argument('video'); p.add_argument('sortie'); p.add_argument('titres'); p.add_argument('--apercu', default=None)
p.add_argument('--maxrate', default='3400k', help='débit vidéo maximal (fichier sous 100 Mo pour GitHub)')
A = p.parse_args(); T = json.load(open(A.titres))
cap = cv2.VideoCapture(A.video); FPS = cap.get(5); W, H = int(cap.get(3)), int(cap.get(4))


def lire(k): cap.set(cv2.CAP_PROP_POS_FRAMES, k); return cap.read()[1]


def fond(z, masque):
    return cv2.inpaint(z, cv2.dilate(masque.astype(np.uint8), np.ones((7, 7), np.uint8)), 6, cv2.INPAINT_TELEA)


def texte_clair(z, seuil=12):
    """pixels plus clairs que le fond local (lettres d'un titre clair)."""
    g = cv2.cvtColor(z, cv2.COLOR_BGR2GRAY).astype(np.float32); bg = cv2.morphologyEx(g, cv2.MORPH_OPEN, np.ones((25, 25), np.uint8))
    return (g - bg) > seuil


PREP = []
for t in T:
    x0, y0, x1, y1 = t['boite']; ref = lire(t['ref'])[y0:y1, x0:x1]
    g = cv2.cvtColor(ref, cv2.COLOR_BGR2GRAY)
    n, lb, st, _ = cv2.connectedComponentsWithStats((g > 200).astype(np.uint8))
    m = np.isin(lb, [j for j in range(1, n) if st[j, 4] > 60])  # corps des lettres (les petits points ne comptent pas)
    tout = texte_clair(ref, 15) | cv2.dilate(m.astype(np.uint8), np.ones((5, 5), np.uint8)).astype(bool)
    bg = fond(ref, tout).astype(np.float32); L = ref.astype(np.float32)
    alpha = np.clip((L - bg).max(2) / np.maximum(255 - bg.max(2), 30), 0, 1)
    alpha[~cv2.dilate(m.astype(np.uint8), np.ones((5, 5), np.uint8)).astype(bool)] = 0  # lettres seules, bords adoucis compris
    couleur = np.median(L[m], 0)
    lettres = alpha > 0.35
    # 1re image où le titre français est en place : ses lettres couvrent celles de la référence
    debut_fr = None
    for k in range(t['de'], t['a'] + 1):
        z = lire(k)[y0:y1, x0:x1]; tc = texte_clair(z, 40)
        iou = (tc & lettres).sum() / max((tc | lettres).sum(), 1)
        if iou > 0.6 and tc.sum() > 0.7 * lettres.sum(): debut_fr = k; break
    print(f"titre {t['ref']} : refait de {t['de']} à {debut_fr - 1}, nettoyé jusqu'à {t['a']}", flush=True)
    PREP.append(dict(t=t, alpha=alpha, couleur=couleur, lettres=lettres, debut_fr=debut_fr))


def corrige(f, k):
    for P in PREP:
        t = P['t']; x0, y0, x1, y1 = t['boite']
        if not (t['de'] <= k <= t['a']): continue
        z = f[y0:y1, x0:x1].copy()
        # tout le titre est refait : fond reconstruit sous les lettres (et sous les restes), lettres propres reposées
        if k < P['debut_fr']:  # fondu : titre polonais effacé, titre français au même niveau de lumière
            tc = texte_clair(z, 8); tc = cv2.morphologyEx(tc.astype(np.uint8), cv2.MORPH_OPEN, np.ones((2, 2), np.uint8)) > 0
            if tc.sum() < 30: continue  # rien d'affiché encore (noir)
            pres = cv2.dilate((P['alpha'] > 0.03).astype(np.uint8), np.ones((61, 61), np.uint8)) > 0
            tc = tc | ((cv2.morphologyEx(cv2.cvtColor(z, cv2.COLOR_BGR2GRAY), cv2.MORPH_CLOSE, np.ones((5, 5), np.uint8)).astype(np.int16)
                        - cv2.cvtColor(z, cv2.COLOR_BGR2GRAY) > 18) & pres)
        else:
            pres = cv2.dilate((P['alpha'] > 0.03).astype(np.uint8), np.ones((61, 61), np.uint8)) > 0
            gris = cv2.cvtColor(z, cv2.COLOR_BGR2HSV)[..., 1] < 70  # restes gris / blancs / noirs (pas la veste rouge du décor)
            sombres = (cv2.morphologyEx(cv2.cvtColor(z, cv2.COLOR_BGR2GRAY), cv2.MORPH_CLOSE, np.ones((5, 5), np.uint8)).astype(np.int16)
                       - cv2.cvtColor(z, cv2.COLOR_BGR2GRAY) > 25)
            tc = ((texte_clair(z, 15) & gris) | (sombres & gris)) & pres
        g = cv2.cvtColor(z, cv2.COLOR_BGR2GRAY).astype(np.float32)
        b = fond(z, tc).astype(np.float32); gb = cv2.cvtColor(b.astype(np.uint8), cv2.COLOR_BGR2GRAY).astype(np.float32)
        if k < P['debut_fr']:
            niveau = float(np.clip(np.percentile((g - gb)[tc], 80) / max(np.median(P['couleur']) - np.median(gb[tc]), 30), 0, 1))
        else:
            niveau = 1.0
        a = (P['alpha'] * niveau)[..., None]
        z = b * (1 - a) + P['couleur'][None, None, :] * a
        o = f.copy(); o[y0:y1, x0:x1] = np.clip(z, 0, 255).astype(np.uint8); return o
    return f


if A.apercu:
    os.makedirs(A.apercu, exist_ok=True)
    for P in PREP:
        t = P['t']; x0, y0, x1, y1 = t['boite']; d = P['debut_fr']
        ks = list(range(max(t['de'], d - 16), d + 3)) + [d + 30, t['a']]
        tiles = []
        for k in ks:
            f = lire(k); g = corrige(f, k)
            tiles.append(np.vstack([f[y0:y1, x0:x1], g[y0:y1, x0:x1], np.zeros((4, x1 - x0, 3), np.uint8)]))
        cv2.imwrite(f"{A.apercu}/titre_{t['ref']}.jpg", np.vstack([np.hstack(tiles[i:i + 4]) for i in range(0, len(tiles) - len(tiles) % 4, 4)]))
    sys.exit()

w = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-', '-i', A.video,
                      '-map', '0:v', '-map', '1:a', '-c:v', 'libx264', '-preset', 'slow', '-crf', '18', '-maxrate', A.maxrate, '-bufsize', str(2 * int(A.maxrate.rstrip('k'))) + 'k',
                      '-profile:v', 'high', '-pix_fmt', 'yuv420p', '-c:a', 'copy', '-movflags', '+faststart', A.sortie], stdin=subprocess.PIPE)
cap.set(cv2.CAP_PROP_POS_FRAMES, 0); k = 0
while True:
    ok, f = cap.read()
    if not ok: break
    w.stdin.write(np.ascontiguousarray(corrige(f, k)).tobytes()); k += 1
w.stdin.close(); w.wait(); print(k, 'images ->', A.sortie)
