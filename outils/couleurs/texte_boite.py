"""Efface les écritures (nom de marque, petites lignes) imprimées sur des boîtes blanches, image par image.

Usage : python3 texte_boite.py entree.mp4 sortie.mp4 regles.json [--apercu dossier]
regles.json : [{"debut": 0, "fin": 3.2, "haut": [[t, y_min], ...], "exclure": [[t0, t1, x, y, w, h], ...]}]
  haut : rien n'est touché au-dessus de y_min (ciel clair), interpolé dans le temps.
  Réglages facultatifs : "papier_min" (165 ; 185-190 : seul le papier blanc compte), "chroma_max" (22 ; 9 papier blanc, 20 carton crème),
  "contraste" (16 ; 5-7 pour une écriture floue), "noyau" (31 ; 51-91 pour une grosse tache grise), "elargir" (5 ; 9-15),
  "passes" (1 ; 2-3), "chroma_texte" (10 : au-delà, petit dessin coloré gardé), "chroma_dessin" (11 : grand dessin coloré protégé).
  Exemple : exemple_regles_texte_boite.json (boîtes tenues et empilées, puis couvercle flou ; 15/12/2026).
Principe : fond local (fermeture morphologique) clair et peu coloré = papier blanc ; traits plus sombres que ce fond,
petits, pas collés à une grande zone sombre (dessin du châle sur la boîte, bord de boîte) = écriture -> rebouchés
avec le blanc autour (cv2.inpaint). Le reste de l'image n'est pas touché. Sortie sans perte.
"""
import sys, json, subprocess, os
import numpy as np, cv2


def interp(kf, t):
    kf = sorted(kf)
    if t <= kf[0][0]:
        return kf[0][1]
    for (t0, v0), (t1, v1) in zip(kf, kf[1:]):
        if t0 <= t <= t1:
            return v0 + (v1 - v0) * (t - t0) / (t1 - t0)
    return kf[-1][1]


def masque_texte(img, r, t):
    H, W = img.shape[:2]
    lab = cv2.cvtColor(img, cv2.COLOR_BGR2LAB)
    L = lab[..., 0]
    k = r.get('noyau', 31)
    bg = cv2.morphologyEx(L, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (k, k)))
    chroma = np.hypot(lab[..., 1].astype(np.float32) - 128, lab[..., 2].astype(np.float32) - 128)
    chroma_bg = cv2.morphologyEx(chroma.astype(np.uint8), cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (k, k)))
    papier = (bg > r.get('papier_min', 165)) & (chroma_bg < r.get('chroma_max', 22))
    d = ((bg.astype(np.int16) - L) > r.get('contraste', 16)) & papier
    ymin = int(interp(r['haut'], t)) if 'haut' in r else 0
    d[:ymin] = False
    for t0, t1, x, y, w, h in r.get('exclure', []):
        if t0 <= t < t1:
            d[y:y + h, x:x + w] = False
    # grandes zones sombres (dessin du châle, fond hors de la boîte) : rien de collé à elles n'est de l'écriture
    sombre = ((bg.astype(np.int16) - L) > 30) | (bg <= r.get('papier_min', 165))
    n, lab_s, st, _ = cv2.connectedComponentsWithStats(sombre.astype(np.uint8), 8)
    grand = np.isin(lab_s, np.where(st[:, cv2.CC_STAT_AREA] > r.get('grand', 4000))[0]) & sombre
    # dessin coloré imprimé sur la boîte (le châle, son bouton) : grandes zones colorées, rien de collé à elles
    col = (chroma > r.get('chroma_dessin', 11)) & (L < 215)
    n, lab_c, st, _ = cv2.connectedComponentsWithStats(col.astype(np.uint8), 8)
    grand |= np.isin(lab_c, np.where(st[:, cv2.CC_STAT_AREA] > r.get('grand_dessin', 1500))[0]) & col
    grand = cv2.dilate(grand.astype(np.uint8), np.ones((7, 7), np.uint8)) > 0
    n, lab_d, st, _ = cv2.connectedComponentsWithStats(d.astype(np.uint8), 8)
    garde = np.zeros(n, bool)
    touche = np.zeros(n, bool)
    touche[np.unique(lab_d[grand & d])] = True
    for i in range(1, n):
        x, y, w, h, a = st[i]
        if touche[i] or a < 4 or h > r.get('h_max', 80) or w > r.get('w_max', 280) or h < 2:
            continue
        if w / max(h, 1) > 25 or a / float(w * h) < 0.06:
            continue
        if chroma[y:y + h, x:x + w][lab_d[y:y + h, x:x + w] == i].mean() > r.get('chroma_texte', 10):
            continue   # petit dessin coloré (châle imprimé sur le dessus d'une boîte), pas de l'écriture grise
        garde[i] = True
    m = garde[lab_d]
    e = r.get('elargir', 5)
    return cv2.dilate(m.astype(np.uint8) * 255, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (e, e)))


def main():
    src, dst, fr = sys.argv[1:4]
    regles = json.load(open(fr))
    apercu = sys.argv[sys.argv.index('--apercu') + 1] if '--apercu' in sys.argv else None
    cap = cv2.VideoCapture(src)
    fps = cap.get(cv2.CAP_PROP_FPS); W = int(cap.get(3)); H = int(cap.get(4))
    p = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-s', '%dx%d' % (W, H), '-r', str(fps),
                          '-i', '-', '-c:v', 'libx264', '-qp', '0', '-preset', 'ultrafast', '-pix_fmt', 'yuv444p', dst], stdin=subprocess.PIPE)
    i = 0
    if apercu:
        os.makedirs(apercu, exist_ok=True)
    while True:
        ok, img = cap.read()
        if not ok:
            break
        t = i / fps
        for r in regles:
            for passe in range(r.get('passes', 1) if r['debut'] <= t < r['fin'] else 0):
                m = masque_texte(img, r, t)
                if m.any():
                    out = cv2.inpaint(img, m, r.get('rayon', 4), cv2.INPAINT_TELEA)
                    if apercu and i % 6 == 0 and passe == 0:
                        v = img.copy(); v[m > 0] = (0, 0, 255)
                        cv2.imwrite('%s/%04d.jpg' % (apercu, i), np.hstack([img, v, out]))
                    img = out
        p.stdin.write(img.tobytes()); i += 1
    p.stdin.close(); p.wait()
    print('%d images' % i)


if __name__ == '__main__':
    main()
