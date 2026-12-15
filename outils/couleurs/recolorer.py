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
  "exclure": [[x, y, w, h], ...],                         # facultatif : rectangles laissés tels quels (visage, objet de même couleur)
  "angle": [54, 80]}                                       # (v3) facultatif : teinte gardée, en degrés (camel ≈ 60-67, peau ≈ 40-45)
 {"bouton": [11.5, 379, 680, 34], "debut": 11.1, "fin": 12.4}   # t, x, y, rayon : disque sombre sur l'écran du bouton, suivi
   (v3.4) "dessin": "marche" : quand l'écran est allumé (chiffres clairs), symbole marche/arrêt dessiné à la place des chiffres ;
   écran éteint : le bouton d'origine reste tel quel. "taille" (0.40 du rayon) : taille du symbole.
 {"led": true, "debut": 16.3, "fin": 18.4, "zone": [x, y, w, h]}   # (v2) bouton LUMINEUX (bleu, rouge, vert) -> bouton noir :
   seuls les pixels vifs (couleur forte, "chroma": 45, "Lmin": 60) dans le disque inscrit au rectangle deviennent noirs ;
   le doigt (peau, peu colorée) et le tissu hors du disque restent. "zones" : rectangle qui suit le bouton (interpolé).
   "seul": "bleu" | "rouge" | "vert" : seulement cette lumière ; "suivre": true : le disque suit la lumière (selfie qui bouge).
   (v3.5) "garder": true : la lumière n'est pas éteinte mais remise comme dans l'origine (à mettre APRÈS les règles de couleur).
   (v3.1) "bmin": 30 : seulement les pixels bien jaunes/orangés (b - 128 > 30) : lumière orange sous un doigt rosé, sur un châle bordeaux.
 {"gomme": true, "debut": 0, "fin": 0.62, "zones": [[t, x, y, w, h], ...]}   # (v3.2) objet effacé (bouton apparu sur un t-shirt) :
   disque rebouché avec le tissu autour (cv2.inpaint) ; "gris_max" (140) : les pixels plus clairs (châle, zip) restent.
   (v3.3) "proteger_clair": true : le clair gardé (châle au bord du disque) ne déteint pas dans le rebouchage.
   (v3.3) "depuis": 6.83 : le disque est repris dans cette image-là (même endroit, sans l'objet), recalée sur le mouvement
   (corrélation de phase autour du disque) et fondue (bord doux) : la vraie maille du tissu, pas une tache lisse.
Sortie sans perte (x264 qp 0, yuv444p), son copié. --apercu : image avant | masque | après au milieu de chaque règle.
"""
import json, os, subprocess, sys
import numpy as np, cv2

VERSION = 'v3.5'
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
    if 'angle' in r:   # (v3) seulement cette teinte (angle de (a, b) en degrés) : sépare un châle camel de la peau
        h = np.degrees(np.arctan2(b, a)); a1, a2 = r['angle']; e = r.get('angle_doux', 5)
        m *= np.clip(1 + (h - a1) / e, 0, 1) * np.clip(1 + (a2 - h) / e, 0, 1)
    z = zone_a(r, t)
    if z:
        m *= masque_rect(H, W, z, r.get('zone_bord', 12))   # (v3) "zone_bord": 0 = bord net (deux règles qui se touchent)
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
    if r.get('dessin') == 'marche':   # (v3.4) écran allumé (chiffres clairs) -> symbole marche/arrêt ; écran éteint : bouton d'origine
        ri = max(int(R * r.get('interieur', 0.72) * 0.85), 2)
        dm = np.zeros((H, W), np.uint8); cv2.circle(dm, (x, y), ri, 1, -1)
        v = g[dm > 0].astype(np.float32)
        fond = np.percentile(v, 20)
        clair = v[(v > fond + r.get('ecart', 60)) & (v > 110)]
        frac = len(clair) / max(len(v), 1)
        on = etat.get('allume', False)
        if frac > r.get('seuil_on', 0.03):
            on, etat['eteint'] = True, 0
        elif frac < r.get('seuil_off', 0.015):
            etat['eteint'] = etat.get('eteint', 0) + 1
            if etat['eteint'] >= 3:
                on = False
        etat['allume'] = on
        if os.environ.get('RECOL_DEBUG'):
            print('bouton %.0f,%.0f frac %.3f %s' % (x, y, frac, 'ON' if on else '-'))
        if not on:
            return img
        if len(clair) > 5:
            etat['clair'] = float(np.median(clair))
        lum = max(etat.get('clair', 200), 170)
    m = np.zeros((H, W), np.float32)
    cv2.circle(m, (x, y), max(int(R * r.get('interieur', 0.72)), 2), 1, -1)
    m = cv2.GaussianBlur(m, (0, 0), 1.2)
    out = img.astype(np.float32) * (1 - m[..., None]) + np.array(coul, np.float32) * m[..., None]
    if r.get('dessin') == 'marche':
        out = marche(out, x, y, R * r.get('taille', 0.40), lum, coul)
    return out.round().astype(np.uint8)


def marche(out, x, y, rs, lum, coul):
    """(v3.4) symbole marche/arrêt (cercle ouvert en haut + trait), clair comme les chiffres d'origine, bords doux."""
    H, W = out.shape[:2]
    k = 4; S = int(rs * 1.6) + 4
    x0, y0 = int(x) - S, int(y) - S
    c = np.zeros((2 * S * k, 2 * S * k), np.uint8)
    ep = max(int(round(rs * 0.22 * k)), k)
    cx = cy = S * k
    cv2.ellipse(c, (cx, cy), (int(rs * k), int(rs * k)), -90, 38, 322, 255, ep, cv2.LINE_AA)
    cv2.line(c, (cx, cy - int(rs * 1.22 * k)), (cx, cy - int(rs * 0.25 * k)), 255, ep, cv2.LINE_AA)
    m = cv2.resize(c, (2 * S, 2 * S), interpolation=cv2.INTER_AREA).astype(np.float32) / 255
    m = cv2.GaussianBlur(m, (0, 0), max(rs / 18, 0.5)) * 0.92
    a0, b0 = max(x0, 0), max(y0, 0); a1, b1 = min(x0 + 2 * S, W), min(y0 + 2 * S, H)
    m = m[b0 - y0:b1 - y0, a0 - x0:a1 - x0]
    col = np.array([lum + 4, lum, lum - 4], np.float32)   # gris clair un peu froid
    z = out[b0:b1, a0:a1]
    out[b0:b1, a0:a1] = z * (1 - m[..., None]) + col * m[..., None]
    return out


def led(img, r, t, etat=None, orig=None):
    """bouton lumineux -> noir : pixels vifs du disque inscrit dans la zone, peints en noir de bouton (relief léger gardé).
    (v3.5) "garder": true : la lumière est remise telle qu'elle est dans la vidéo d'origine (orig), après le changement de
    couleur du châle (qui la rendait rose saumon) ; le masque est calculé sur l'image d'origine."""
    H, W = img.shape[:2]
    x, y, w, h = [float(v) for v in zone_a(r, t)]
    garder = bool(r.get('garder')) and orig is not None
    lab = cv2.cvtColor(orig if garder else img, cv2.COLOR_BGR2LAB).astype(np.float32)
    L = lab[..., 0]
    ch = np.hypot(lab[..., 1] - 128, lab[..., 2] - 128)
    m = np.clip((ch - r.get('chroma', 45)) / 10 + 1, 0, 1) * np.clip((L - r.get('Lmin', 60)) / 10, 0, 1)
    if 'Lmax' in r:   # doigt éclairé par la lumière (plus clair que la lentille) : gardé
        m *= np.clip((r['Lmax'] - L) / 10, 0, 1)
    seul = r.get('seul')   # facultatif : une seule couleur de lumière (le reste du disque, ex. lueur rouge du tissu, reste)
    if seul == 'bleu':
        m *= np.clip((-(lab[..., 2] - 128) - 12) / 8, 0, 1)
    elif seul == 'rouge':
        m *= np.clip(((lab[..., 1] - 128) - r.get('amin', 35)) / 10, 0, 1)
    elif seul == 'vert':
        m *= np.clip((-(lab[..., 1] - 128) - 15) / 8, 0, 1)
    if 'bmin' in r:   # (v3.1) lumière orange : jaune fort (b) ; le doigt rosé et le châle bordeaux (b ≈ 20) restent
        m *= np.clip(((lab[..., 2] - 128) - r['bmin']) / 8, 0, 1)
    if r.get('suivre') and etat is not None:   # la lumière bouge : le disque se recentre sur elle, image par image
        cx, cy = etat.get('c', (x + w / 2, y + h / 2))
        mg = r.get('marge', max(w, h) / 2)
        x0, y0 = int(max(cx - w / 2 - mg, 0)), int(max(cy - h / 2 - mg, 0))
        x1, y1 = int(min(cx + w / 2 + mg, W)), int(min(cy + h / 2 + mg, H))
        b = (m[y0:y1, x0:x1] > 0.5).astype(np.uint8)
        n, lb, st, ce = cv2.connectedComponentsWithStats(b)
        ok = [i for i in range(1, n) if st[i, 4] >= r.get('min_px', 4)]
        if ok:   # la tache la plus proche de la position d'avant (pas la plus grosse : une lueur voisine ne l'attire pas)
            i = min(ok, key=lambda i: np.hypot(ce[i][0] + x0 - cx, ce[i][1] + y0 - cy))
            cx, cy = ce[i][0] + x0, ce[i][1] + y0
        etat['c'] = (cx, cy)
        x, y = cx - w / 2, cy - h / 2
    if r.get('blanc'):   # aussi le symbole blanc (L très haut, peu coloré)
        m = np.maximum(m, np.clip((L - r.get('Lblanc', 215)) / 10, 0, 1))
    d = np.zeros((H, W), np.float32)
    cv2.ellipse(d, (int(x + w / 2), int(y + h / 2)), (max(int(w / 2), 1), max(int(h / 2), 1)), 0, 0, 360, 1, -1)
    m *= cv2.GaussianBlur(d, (0, 0), 2)
    m8 = cv2.morphologyEx((m * 255).astype(np.uint8), cv2.MORPH_CLOSE, np.ones((5, 5), np.uint8))
    m = cv2.GaussianBlur(cv2.dilate(m8, np.ones((3, 3), np.uint8)).astype(np.float32) / 255, (0, 0), 1.5)
    if etat is not None:
        if 'm' in etat:
            m = 0.7 * m + 0.3 * etat['m']
        etat['m'] = m
    if garder:
        out = img.astype(np.float32) * (1 - m[..., None]) + orig.astype(np.float32) * m[..., None]
        return out.round().astype(np.uint8), m
    noir = r.get('noir', [30, 128, 128])
    Ln = noir[0] + (L - L.mean()) * 0.06
    new = np.dstack([np.clip(Ln, 0, 255), np.full_like(L, noir[1]), np.full_like(L, noir[2])]).astype(np.uint8)
    rgb = cv2.cvtColor(new, cv2.COLOR_LAB2BGR).astype(np.float32)
    out = img.astype(np.float32) * (1 - m[..., None]) + rgb * m[..., None]
    return out.round().astype(np.uint8), m


def gomme(img, r, t, ref=None):
    """(v3.2) objet effacé (bouton apparu sur un t-shirt dans une pub IA) : disque de la zone rebouché avec le tissu autour
    (cv2.inpaint) ; les pixels plus clairs que "gris_max" (châle clair, fermeture éclair qui passe devant) restent.
    (v3.3) ref = image "depuis" (sans l'objet) : le disque est repris dedans, recalé et fondu."""
    H, W = img.shape[:2]
    x, y, w, h = [float(v) for v in zone_a(r, t)]
    if ref is not None:
        cx, cy, R = x + w / 2, y + h / 2, max(w, h) / 2
        m = 3 * int(R)   # fenêtre de recalage autour du disque (le disque lui-même ne compte pas)
        x0, y0, x1, y1 = int(max(cx - m, 0)), int(max(cy - m, 0)), int(min(cx + m, W)), int(min(cy + m, H))
        a = cv2.cvtColor(img[y0:y1, x0:x1], cv2.COLOR_BGR2GRAY).astype(np.float32)
        b = cv2.cvtColor(ref[y0:y1, x0:x1], cv2.COLOR_BGR2GRAY).astype(np.float32)
        yy, xx = np.mgrid[y0:y1, x0:x1]
        hors = (np.hypot(xx - cx, yy - cy) > R * 1.2).astype(np.float32)
        a, b = a * hors + a[hors > 0].mean() * (1 - hors), b * hors + b[hors > 0].mean() * (1 - hors)
        (dx, dy), _ = cv2.phaseCorrelate(b, a, cv2.createHanningWindow(a.shape[::-1], cv2.CV_32F))
        dec = cv2.warpAffine(ref, np.float32([[1, 0, dx], [0, 1, dy]]), (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
        d = np.zeros((H, W), np.float32)
        cv2.circle(d, (int(round(cx)), int(round(cy))), int(R), 1, -1)
        d = cv2.GaussianBlur(d, (0, 0), r.get('fondu', 4))[..., None]
        return (img * (1 - d) + dec * d).round().astype(np.uint8)
    d = np.zeros((H, W), np.uint8)
    cv2.ellipse(d, (int(x + w / 2), int(y + h / 2)), (max(int(w / 2), 1), max(int(h / 2), 1)), 0, 0, 360, 255, -1)
    g = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    clair = g > r.get('gris_max', 140)
    d[clair] = 0
    if r.get('proteger_clair'):   # (v3.3) le clair gardé (châle qui passe devant) ne déteint pas dans le rebouchage
        pres = cv2.dilate(d, np.ones((15, 15), np.uint8)) > 0
        autour = pres & ~clair & (d == 0)
        if autour.any():
            tmp = img.copy(); tmp[pres & clair] = np.median(img[autour], 0).astype(np.uint8)
            out = cv2.inpaint(tmp, d, r.get('rayon', 5), cv2.INPAINT_TELEA)
            out[clair] = img[clair]
            return out
    return cv2.inpaint(img, d, r.get('rayon', 5), cv2.INPAINT_TELEA)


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
            t = min((r['debut'] + r['fin']) / 2, r['debut'] + 1.0)
            im = image_a(src, t, W, H)
            if 'cible' in r or 'led' in r:
                o, m = (recolorer if 'cible' in r else led)(im, r, t)
                mm = cv2.cvtColor((m * 255).astype(np.uint8), cv2.COLOR_GRAY2BGR)
            else:
                o = gomme(im, r, t) if 'gomme' in r else bouton(im, r, {})
                mm = np.abs(o.astype(int) - im.astype(int)).astype(np.uint8) * 4
            cv2.imwrite(os.path.join(apercu, 'regle%02d_%.1f.jpg' % (k, t)),
                        cv2.resize(np.hstack([im, mm, o]), (W * 3 // 2, H // 2)), [cv2.IMWRITE_JPEG_QUALITY, 88])
        print('aperçus dans', apercu)
        return
    lec = subprocess.Popen(['ffmpeg', '-v', 'error', '-i', src, '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-'], stdout=subprocess.PIPE)
    ecr = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-s', '%dx%d' % (W, H), '-r', str(fps),
                            '-i', '-', '-i', src, '-map', '0:v', '-map', '1:a?', '-c:v', 'libx264', '-qp', '0', '-preset', 'ultrafast',
                            '-pix_fmt', 'yuv444p', '-c:a', 'copy', dst], stdin=subprocess.PIPE)
    n = 0; etats = {}; refs = {}
    while True:
        b = lec.stdout.read(W * H * 3)
        if len(b) < W * H * 3:
            break
        t = n / fps
        img = np.frombuffer(b, np.uint8).reshape(H, W, 3)
        orig = img   # (v3.5) image d'origine, pour "garder" une lumière
        if not seul or seul[0] <= t <= seul[1]:
            for k, r in enumerate(regles):
                if r['debut'] <= t < r['fin']:
                    if 'cible' in r:
                        img = recolorer(img, r, t, etats.setdefault(k, {}))[0]
                    elif 'led' in r:
                        img = led(img, r, t, etats.setdefault(k, {}), orig)[0]
                    elif 'gomme' in r:
                        img = gomme(img, r, t, refs.get(k))
                    else:
                        img = bouton(img, r, etats.setdefault(k, {}))
        for k, r in enumerate(regles):   # (v3.3) image de référence d'une gomme "depuis" (gardée après ses propres règles)
            if 'depuis' in r and k not in refs and t >= r['depuis'] - 0.5 / fps:
                refs[k] = img.copy()
        ecr.stdin.write(np.ascontiguousarray(img).tobytes())
        n += 1
    ecr.stdin.close(); ecr.wait(); lec.wait()
    for k, e in etats.items():
        if 'cible' in regles[k] or 'led' in regles[k] or 'gomme' in regles[k]:
            continue
        print('  bouton règle %d : %d image(s) sans peinture (suivi incertain)' % (k, e.get('rate', 0)))
    print('%s : %d images, %s (%s)' % (dst, n, 'ok' if ecr.returncode == 0 else 'ERREUR', VERSION))


if __name__ == '__main__':
    main()
