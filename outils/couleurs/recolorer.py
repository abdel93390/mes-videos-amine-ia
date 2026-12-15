#!/usr/bin/env python3
"""Recolore le châle d'une vidéo dans les couleurs de l'élève (beige, vert, bordeaux), plan par plan, sans IA (0 €).
Garde les plis et l'ombre (seule la teinte et la clarté moyenne changent) ; la doublure grise, la peau et le décor restent.
Peut aussi cacher l'écran d'un bouton concurrent (« 45° ») : disque sombre suivi image par image.

usage : python3 recolorer.py source.mp4 sortie.mp4 regles.json [--apercu dossier] [--seul debut fin]
regles.json : liste de règles, appliquées dans l'ordre :
 {"debut": 3.0, "fin": 6.1, "cible": "bordeaux",          # beige | vert | bordeaux | [L, a, b] (Lab OpenCV 8 bits)
  "echantillon": [3.5, 360, 700],                          # t, x, y d'un point du châle (couleur de départ, médiane 15x15)
  "tol": 14, "doux": 8,                                    # écart de teinte toléré (a, b) et fondu du masque
  "Lmin": 25, "Lmax": 250,                                 # clarté gardée (exclut le noir et le blanc pur)
  "zone": [x, y, w, h],                                    # facultatif : seulement dans ce rectangle (bord adouci)
  "zones": [[t, x, y, w, h], ...],                         # facultatif : rectangle qui bouge (interpolé)
  "exclure": [[x, y, w, h], ...]}                          # facultatif : rectangles laissés tels quels (visage, objet de même couleur)
 {"bouton": [11.5, 379, 680, 34], "debut": 11.1, "fin": 12.4}   # t, x, y, rayon : disque sombre sur l'écran du bouton, suivi
Sortie sans perte (x264 qp 0, yuv444p), son copié. --apercu : image avant | masque | après au milieu de chaque règle.
"""
import json, os, subprocess, sys
import numpy as np, cv2

VERSION = 'v1'
CIBLES = {'beige': (215, 132, 140), 'vert': (139, 126, 155), 'bordeaux': (94, 159, 147)}


def info(f):
    o = subprocess.run(['ffprobe', '-v', 'error', '-select_streams', 'v:0', '-show_entries', 'stream=width,height,r_frame_rate',
                        '-of', 'csv=p=0', f], capture_output=True, text=True).stdout.strip().split(',')
    a, b = o[2].split('/')
    return int(o[0]), int(o[1]), float(a) / float(b)


def image_a(f, t, W, H):
    b = subprocess.run(['ffmpeg', '-v', 'error', '-ss', str(t), '-i', f, '-frames:v', '1', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-'],
                       capture_output=True).stdout
    return np.frombuffer(b[:W * H * 3], np.uint8).reshape(H, W, 3)


def zone_a(r, t):
    if 'zones' in r:
        z = r['zones']
        if t <= z[0][0]:
            return z[0][1:]
        for a, b in zip(z, z[1:]):
            if a[0] <= t <= b[0]:
                k = (t - a[0]) / max(b[0] - a[0], 1e-6)
                return [a[i] + (b[i] - a[i]) * k for i in range(1, 5)]
        return z[-1][1:]
    return r.get('zone')


def masque_rect(H, W, z, bord=12):
    m = np.zeros((H, W), np.float32)
    x, y, w, h = [int(round(v)) for v in z]
    m[max(y, 0):y + h, max(x, 0):x + w] = 1
    return cv2.GaussianBlur(m, (0, 0), bord) if bord else m


def recolorer(img, r, t, etat=None):
    H, W = img.shape[:2]
    lab = cv2.cvtColor(img, cv2.COLOR_BGR2LAB).astype(np.float32)
    L, a, b = lab[..., 0], lab[..., 1] - 128, lab[..., 2] - 128
    L0, a0, b0 = r['_src']
    Lt, at, bt = r['_cible']
    a0 -= 128; b0 -= 128; at -= 128; bt -= 128
    # teinte : distance au vecteur (a0, b0) en tenant compte des ombres (la saturation baisse avec la clarté)
    s = np.clip(L / max(L0, 1), 0.35, 1.3)
    d = np.hypot(a - a0 * s, b - b0 * s)
    tol, doux = r.get('tol', 14), r.get('doux', 8)
    m = np.clip(1 - (d - tol) / doux, 0, 1)
    m *= np.clip((L - r.get('Lmin', 25)) / 10, 0, 1) * np.clip((r.get('Lmax', 250) - L) / 10, 0, 1)
    z = zone_a(r, t)
    if z:
        m *= masque_rect(H, W, z)
    for ex in r.get('exclure', []):
        m *= 1 - masque_rect(H, W, ex, 6)
    # nettoyage : points isolés enlevés, trous bouchés, bord adouci
    m8 = (m * 255).astype(np.uint8)
    m8 = cv2.morphologyEx(m8, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
    m8 = cv2.morphologyEx(m8, cv2.MORPH_CLOSE, np.ones((7, 7), np.uint8))
    m = cv2.GaussianBlur(m8.astype(np.float32) / 255, (0, 0), 1.2)
    if etat is not None:   # masque lissé dans le temps : pas de scintillement des zones d'ombre
        if 'm' in etat:
            m = (1 - r.get('lisse', 0.35)) * m + r.get('lisse', 0.35) * etat['m']
        etat['m'] = m
    # nouvelle couleur : clarté moyenne de la cible, plis gardés ; teinte de la cible, petites variations gardées
    g = r.get('relief', float(np.clip((Lt / max(L0, 1)) ** 0.5, 0.6, 1.6)))
    Ln = Lt + (L - L0) * g
    an = at * np.clip(L / max(L0, 1), 0.5, 1.2) + (a - a0 * s) * 0.35
    bn = bt * np.clip(L / max(L0, 1), 0.5, 1.2) + (b - b0 * s) * 0.35
    new = np.dstack([np.clip(Ln, 0, 255), np.clip(an + 128, 0, 255), np.clip(bn + 128, 0, 255)]).astype(np.uint8)
    rgb = cv2.cvtColor(new, cv2.COLOR_LAB2BGR).astype(np.float32)
    out = img.astype(np.float32) * (1 - m[..., None]) + rgb * m[..., None]
    return out.round().astype(np.uint8), m


def bouton(img, r, etat):
    """disque sombre sur l'écran ou le logo du bouton (chiffres « 45° », logo blanc), suivi image par image.
    1re image : le bouton est cherché autour du point donné (disque sombre le plus net) ; ensuite suivi par corrélation.
    Image où le suivi doute (main devant, flou) : rien n'est peint."""
    H, W = img.shape[:2]
    R = int(r['bouton'][3])
    g = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    if 'modele' not in etat:
        x, y = int(r['bouton'][1]), int(r['bouton'][2])
        s = 0 if r.get('exact') else r.get('cherche', 60)
        d = np.full((2 * R + 9, 2 * R + 9), 200, np.uint8); cv2.circle(d, (R + 4, R + 4), R, 30, -1)
        x0, y0 = max(x - s - R - 4, 0), max(y - s - R - 4, 0)
        zone = g[y0:y + s + R + 5, x0:x + s + R + 5]
        res = cv2.matchTemplate(zone, d, cv2.TM_CCOEFF_NORMED)
        _, sc, _, p = cv2.minMaxLoc(res)
        x, y = x0 + p[0] + R + 4, y0 + p[1] + R + 4
        etat['modele'] = g[y - R - 4:y + R + 5, x - R - 4:x + R + 5].copy()
        etat['pos'] = (x, y); etat['sc'] = sc; ok = sc > 0.3 or r.get('exact', False)
    else:
        x, y = etat['pos']
        m0 = etat['modele']; s = r.get('suivi', 2 * R)
        x0, y0 = max(x - s - R - 4, 0), max(y - s - R - 4, 0)
        zone = g[y0:y + s + R + 5, x0:x + s + R + 5]
        ok = False
        if zone.shape[0] > m0.shape[0] and zone.shape[1] > m0.shape[1]:
            res = cv2.matchTemplate(zone, m0, cv2.TM_CCOEFF_NORMED)
            _, sc, _, p = cv2.minMaxLoc(res)
            etat['sc'] = sc
            if sc > r.get('seuil', 0.55):
                x, y = x0 + p[0] + R + 4, y0 + p[1] + R + 4; ok = True
                etat['pos'] = (x, y)
                if sc > 0.8:   # modèle mis à jour (le bouton tourne ou grossit un peu)
                    etat['modele'] = g[y - R - 4:y + R + 5, x - R - 4:x + R + 5].copy()
    if not ok:
        etat['rate'] = etat.get('rate', 0) + 1
        return img
    disque = img[max(y - R, 0):y + R, max(x - R, 0):x + R].reshape(-1, 3)
    coul = np.percentile(disque, 15, axis=0)   # le noir du bouton
    m = np.zeros((H, W), np.float32)
    cv2.circle(m, (x, y), max(int(R * r.get('interieur', 0.72)), 2), 1, -1)
    m = cv2.GaussianBlur(m, (0, 0), 1.2)
    out = img.astype(np.float32) * (1 - m[..., None]) + np.array(coul, np.float32) * m[..., None]
    return out.round().astype(np.uint8)


def main():
    src, dst, fr = sys.argv[1:4]
    regles = json.load(open(fr))
    apercu = sys.argv[sys.argv.index('--apercu') + 1] if '--apercu' in sys.argv else None
    seul = None
    if '--seul' in sys.argv:
        i = sys.argv.index('--seul'); seul = (float(sys.argv[i + 1]), float(sys.argv[i + 2]))
    W, H, fps = info(src)
    for r in regles:
        if 'cible' in r:
            c = r['cible']; r['_cible'] = tuple(CIBLES[c]) if isinstance(c, str) else tuple(c)
            if 'lab' in r:
                r['_src'] = tuple(r['lab'])
            else:
                t, x, y = r['echantillon']
                im = image_a(src, t, W, H)
                p = cv2.cvtColor(im[y - 7:y + 8, x - 7:x + 8], cv2.COLOR_BGR2LAB).reshape(-1, 3)
                r['_src'] = tuple(float(v) for v in np.median(p, 0))
            print('règle %.2f-%.2f : couleur de départ Lab %s -> %s' % (r['debut'], r['fin'], [round(v) for v in r['_src']], r['cible']))
    if apercu:
        os.makedirs(apercu, exist_ok=True)
        for k, r in enumerate(regles):
            t = (r['debut'] + r['fin']) / 2
            im = image_a(src, t, W, H)
            if 'cible' in r:
                o, m = recolorer(im, r, t)
                mm = cv2.cvtColor((m * 255).astype(np.uint8), cv2.COLOR_GRAY2BGR)
            else:
                o = bouton(im, r, {}); mm = np.abs(o.astype(int) - im.astype(int)).astype(np.uint8) * 4
            cv2.imwrite(os.path.join(apercu, 'regle%02d_%.1f.jpg' % (k, t)),
                        cv2.resize(np.hstack([im, mm, o]), (W * 3 // 2, H // 2)), [cv2.IMWRITE_JPEG_QUALITY, 88])
        print('aperçus dans', apercu)
        return
    lec = subprocess.Popen(['ffmpeg', '-v', 'error', '-i', src, '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-'], stdout=subprocess.PIPE)
    ecr = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-s', '%dx%d' % (W, H), '-r', str(fps),
                            '-i', '-', '-i', src, '-map', '0:v', '-map', '1:a?', '-c:v', 'libx264', '-qp', '0', '-preset', 'ultrafast',
                            '-pix_fmt', 'yuv444p', '-c:a', 'copy', dst], stdin=subprocess.PIPE)
    n = 0; etats = {}
    while True:
        b = lec.stdout.read(W * H * 3)
        if len(b) < W * H * 3:
            break
        t = n / fps
        img = np.frombuffer(b, np.uint8).reshape(H, W, 3)
        if not seul or seul[0] <= t <= seul[1]:
            for k, r in enumerate(regles):
                if r['debut'] <= t < r['fin']:
                    img = recolorer(img, r, t, etats.setdefault(k, {}))[0] if 'cible' in r else bouton(img, r, etats.setdefault(k, {}))
        ecr.stdin.write(np.ascontiguousarray(img).tobytes())
        n += 1
    ecr.stdin.close(); ecr.wait(); lec.wait()
    for k, e in etats.items():
        if 'cible' in regles[k]:
            continue
        print('  bouton règle %d : %d image(s) sans peinture (suivi incertain)' % (k, e.get('rate', 0)))
    print('%s : %d images, %s (%s)' % (dst, n, 'ok' if ecr.returncode == 0 else 'ERREUR', VERSION))


if __name__ == '__main__':
    main()
