"""Remplace l'étiquette d'un pot tenu à la main (ex. MyBeet -> Betalia), image par image, en suivant ses mouvements.
Usage : python3 etiquette.py <config.json> <suivi.mp4> <entree.mp4:sortie.mp4> [...] [--apercu apercu.jpg]
- suivi.mp4 : la vidéo où l'on suit le pot (taille d'origine, sans sous-titres de préférence).
- entree/sortie : vidéos à modifier (même nombre d'images ; peuvent être plus grandes, ex. 1080x1920 pour une source 360x640).
config.json :
{ "texture": "photo.png", "tex_quad": [[x,y] x4 : coins de la partie rose de l'étiquette sur la photo, HG HD BD BG],
  "tex_bas": 1060,            # bas de ce qu'on colle sur la photo (bande blanche comprise), sous le bas du quad
  "plans": [ {"images": [a, b], "ref": k, "quad": [[x,y] x4 dans suivi.mp4 à l'image k]} ] }
Les doigts (couleur os) devant le pot sont gardés. L'éclairage du pot d'origine est repris (ombre du cylindre)."""
import json, subprocess, sys
import numpy as np
import cv2

av = [a for a in sys.argv[1:]]
apercu = None
if '--apercu' in av:
    i = av.index('--apercu'); apercu = av[i + 1]; del av[i:i + 2]
CFG = json.load(open(av[0])); SUIVI = av[1]; PAIRES = [a.split(':') for a in av[2:]]


def taille(v):
    o = subprocess.run(['ffprobe', '-v', 'error', '-select_streams', 'v:0', '-show_entries', 'stream=width,height',
                        '-of', 'csv=p=0', v], capture_output=True, text=True).stdout.strip().split(',')
    return int(o[0]), int(o[1])


def lire(v, a, b):
    W, H = taille(v)
    p = subprocess.run(['ffmpeg', '-v', 'error', '-i', v, '-vf', f"select='between(n\\,{a}\\,{b})'", '-vsync', '0',
                        '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], capture_output=True).stdout
    return np.frombuffer(p, np.uint8).reshape(-1, H, W, 3).copy()


def os_mask(f):
    """doigts / os : beige (rouge > vert > bleu), pas rose, pas blanc neutre"""
    f = f.astype(np.int16); R, G, B = f[..., 0], f[..., 1], f[..., 2]
    m = (R - B > 22) & (G - B > 10) & (R - G < 40) & (R > 90)
    m = cv2.morphologyEx(m.astype(np.uint8), cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
    n, lab, st, _ = cv2.connectedComponentsWithStats(m)
    keep = np.zeros(n, bool); keep[1:] = st[1:, cv2.CC_STAT_AREA] >= max(12, m.size // 20000)
    return keep[lab]


def suivre(imgs, k0, quad):
    """homographie de l'image k0 vers chaque image (suivi de points dans l'étiquette, avant et arrière)"""
    n = len(imgs); Hs = [None] * n; Hs[k0] = np.eye(3)
    gris = [cv2.cvtColor(x, cv2.COLOR_RGB2GRAY) for x in imgs]
    q = np.array(quad, np.float32)

    def points(k, Hk):
        m = np.zeros(gris[k].shape, np.uint8)
        qq = cv2.perspectiveTransform(q[None], Hk)[0]
        cv2.fillConvexPoly(m, qq.astype(np.int32), 255)
        m = cv2.dilate(m, np.ones((5, 5), np.uint8))
        m[os_mask(imgs[k])] = 0
        p = cv2.goodFeaturesToTrack(gris[k], 200, 0.01, 3, mask=m)
        return p

    for sens in (1, -1):
        k = k0; Hk = np.eye(3); p = points(k, Hk)
        while 0 <= k + sens < n:
            j = k + sens
            p1, st, _ = cv2.calcOpticalFlowPyrLK(gris[k], gris[j], p, None, winSize=(15, 15), maxLevel=3)
            p0b, st2, _ = cv2.calcOpticalFlowPyrLK(gris[j], gris[k], p1, None, winSize=(15, 15), maxLevel=3)
            ok = (st[:, 0] == 1) & (st2[:, 0] == 1) & (np.linalg.norm(p0b - p, axis=2)[:, 0] < 0.7)
            if ok.sum() >= 8:
                Hs_, inl = cv2.findHomography(p[ok], p1[ok], cv2.RANSAC, 1.5)
            else:
                Hs_ = None
            if Hs_ is None:
                Hs_ = np.eye(3)
            Hk = Hs_ @ Hk; Hs[j] = Hk; k = j
            p = points(k, Hk)
            if p is None or len(p) < 8:
                p = cv2.goodFeaturesToTrack(gris[k], 200, 0.005, 3)
    return Hs


def effacer(f, pl, sc):
    """efface les lettres posées sur le rose de l'étiquette (pot qui tourne trop pour y coller une étiquette) :
    zone de l'étiquette = enveloppe de la plus grande tache rose ; lettres = pixels clairs dans cette zone"""
    H, W = f.shape[:2]
    x0, y0, x1, y1 = [int(v * sc) for v in pl['zone']]
    x0, y0 = max(0, x0), max(0, y0); x1, y1 = min(W, x1), min(H, y1)
    z = f[y0:y1, x0:x1].astype(np.int16); R, G, B = z[..., 0], z[..., 1], z[..., 2]
    rose = ((R - G > 45) & (R > 1.25 * G) & (R > 70) & (R > B + 15) & (G < pl.get('vert_max', 190))).astype(np.uint8)
    k = int(pl.get('lettre', 7) * sc) | 1
    ferme = cv2.morphologyEx(rose, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (k, k)))
    n, lab, st, _ = cv2.connectedComponentsWithStats(ferme)
    if n < 2: return f
    env = np.zeros(rose.shape, np.uint8)
    for i in range(1, n):
        if st[i, cv2.CC_STAT_AREA] < pl.get('aire_min', 150) * sc * sc: continue
        pts = cv2.findNonZero((lab == i).astype(np.uint8)); cv2.fillConvexPoly(env, cv2.convexHull(pts), 1)
    if env.sum() == 0: return f
    env = cv2.erode(env, np.ones((int(2 * sc) | 1,) * 2, np.uint8))
    clair = (z.min(-1) > pl.get('seuil_clair', 110)) | ((z.max(-1) - z.min(-1)) < 60) & (z.mean(-1) > 90)
    osm = os_mask(z.astype(np.uint8))
    lettres = (env > 0) & (rose == 0) & clair & ~osm
    if pl.get('lisse', True):
        # étiquette rose unie : surface lissée à partir du rose seul (garde l'ombre du pot), sans lettres ni logo
        zone_lisse = cv2.dilate(((env > 0) & ((rose > 0) | lettres) & ~osm).astype(np.uint8), np.ones((int(2 * sc) | 1,) * 2, np.uint8)) * env
        if zone_lisse.sum() == 0: return f
        rp = (rose > 0).astype(np.float32); s = pl.get('flou', 6) * sc
        zf = z.astype(np.float32); lis = np.zeros_like(zf)
        den = cv2.GaussianBlur(rp, (0, 0), s)
        for c in range(3): lis[..., c] = cv2.GaussianBlur(zf[..., c] * rp, (0, 0), s) / np.maximum(den, 1e-3)
        grain = zf - cv2.GaussianBlur(zf, (0, 0), 1.5)  # garde un peu de grain pour ne pas faire « plastique »
        loin = cv2.erode(rp, np.ones((int(4 * sc) | 1,) * 2, np.uint8))  # pas de grain près des anciennes lettres (sinon on les devine)
        lis = lis + 0.4 * grain * loin[..., None]
        mm = cv2.GaussianBlur(zone_lisse.astype(np.float32), (0, 0), 0.8 * sc)[..., None]
        g = f.copy(); g[y0:y1, x0:x1] = np.clip(zf * (1 - mm) + lis * mm, 0, 255).astype(np.uint8)
        return g
    m = cv2.dilate(lettres.astype(np.uint8), np.ones((int(2 * sc) | 1,) * 2, np.uint8)) * env
    if m.sum() == 0: return f
    zz = cv2.inpaint(np.ascontiguousarray(f[y0:y1, x0:x1][:, :, ::-1]), m * 255, 5 * sc, cv2.INPAINT_TELEA)[:, :, ::-1]
    zz = zz.astype(np.float32); mm = cv2.GaussianBlur(m.astype(np.float32), (0, 0), 0.8 * sc)[..., None]
    g = f.copy(); g[y0:y1, x0:x1] = (f[y0:y1, x0:x1] * (1 - mm) + zz * mm).astype(np.uint8)
    return g


def bouton(f, pl, sc):
    """remplace le texte clair d'un bouton (ex. « Kup teraz » -> « Commander ») : efface les lettres, réécrit au même
    endroit, à la même largeur, avec la même luminosité (suit les fondus et le bouton qui clignote)"""
    from PIL import Image, ImageDraw, ImageFont
    H, W = f.shape[:2]
    x0, y0, x1, y1 = [int(v * sc) for v in pl['zone']]
    z = f[y0:y1, x0:x1].astype(np.float32); L = z.mean(-1)
    fond = np.percentile(L, 30); haut = np.percentile(L, 99)
    if haut - fond < 25: return f  # pas de texte visible (bouton éteint)
    m = (L > fond + 0.45 * (haut - fond)) & (z.min(-1) > fond)
    m = cv2.dilate(m.astype(np.uint8), np.ones((int(2 * sc) | 1,) * 2, np.uint8))
    g = f.copy()
    g[y0:y1, x0:x1] = cv2.inpaint(np.ascontiguousarray(f[y0:y1, x0:x1][:, :, ::-1]), m * 255, 4 * sc, cv2.INPAINT_TELEA)[:, :, ::-1]
    lettres = z[m > 0]; force = float(np.clip((np.median(lettres.mean(-1)) - fond) / max(1, 235 - fond), 0, 1))
    cx, cy = pl['centre'][0] * sc, pl['centre'][1] * sc; larg = pl['largeur'] * sc
    t = 100; font = ImageFont.truetype(pl.get('police', '/usr/share/fonts/opentype/inter/Inter-Bold.otf'), t)
    t = t * larg / font.getlength(pl['texte']); font = ImageFont.truetype(pl.get('police', '/usr/share/fonts/opentype/inter/Inter-Bold.otf'), max(6, int(t)))
    calq = Image.new('L', (W, H), 0); ImageDraw.Draw(calq).text((cx, cy), pl['texte'], font=font, fill=255, anchor='mm')
    a = np.asarray(calq, np.float32) / 255
    halo = cv2.GaussianBlur(a, (0, 0), 3 * sc) * 0.35
    a = cv2.GaussianBlur(a, (0, 0), 0.5 * sc)
    coul = np.array(pl.get('couleur', [235, 245, 255]), np.float32)
    gg = g.astype(np.float32)
    gg = gg * (1 - halo[..., None] * force) + np.array([150, 210, 255], np.float32) * halo[..., None] * force
    gg = gg * (1 - a[..., None] * force) + coul * a[..., None] * force
    return np.clip(gg, 0, 255).astype(np.uint8)


def pots_auto(imgs, pl):
    """mode auto : sur chaque image (vidéo de suivi), trouve les étiquettes roses (taches roses de forme d'étiquette)
    et renvoie, par image, la liste des quadrilatères (HG, HD, BD, BG), lissés dans le temps"""
    x0, y0, x1, y1 = pl.get('zone', [0, 0, imgs.shape[2], imgs.shape[1]])
    res = []
    for f in imgs:
        z = f[y0:y1, x0:x1].astype(np.int16); R, G, B = z[..., 0], z[..., 1], z[..., 2]
        rose = ((R - G > 60) & (R > 1.5 * G) & (R > 90)).astype(np.uint8)
        rose = cv2.morphologyEx(rose, cv2.MORPH_CLOSE, np.ones((pl.get('fermer', 5),) * 2, np.uint8))
        n, lab, st, cen = cv2.connectedComponentsWithStats(rose)
        qs = []
        for i in range(1, n):
            a = st[i, cv2.CC_STAT_AREA]; w = st[i, cv2.CC_STAT_WIDTH]; h = st[i, cv2.CC_STAT_HEIGHT]
            if not (pl.get('aire_min', 40) <= a <= pl.get('aire_max', 4000)): continue
            if not (0.6 <= h / max(w, 1) <= 2.4) or a / float(w * h) < 0.45: continue
            pts = cv2.findNonZero((lab == i).astype(np.uint8))
            box = cv2.boxPoints(cv2.minAreaRect(pts)) + np.array([x0, y0], np.float32)
            box = box[np.argsort(box[:, 1])]; haut = box[:2][np.argsort(box[:2, 0])]; bas = box[2:][np.argsort(box[2:, 0])]
            qs.append(np.array([haut[0], haut[1], bas[1], bas[0]], np.float32))
        res.append(qs)
    # suivi : on relie les étiquettes d'une image à l'autre ; on ne garde que celles vues dans au moins
    # presence_min des images du plan (sinon l'étiquette clignoterait), trous bouchés, coins lissés
    pistes = []
    for k, qs in enumerate(res):
        for q in qs:
            c = q.mean(0); larg = np.linalg.norm(q[1] - q[0]); best = None
            for p in pistes:
                kd, qd = p[-1]
                if k - kd > 6 or kd == k: continue
                d = np.linalg.norm(qd.mean(0) - c)
                if d < pl.get('saut_max', 10) and abs(np.linalg.norm(qd[1] - qd[0]) - larg) < 0.35 * larg + 2 and (best is None or d < best[0]): best = (d, p)
            if best: best[1].append((k, q))
            else: pistes.append([(k, q)])
    n = len(res); out = [[] for _ in range(n)]
    for p in pistes:
        if len(p) < pl.get('presence_min', 0.5) * n: continue
        ks = np.array([k for k, _ in p]); Q = np.array([q for _, q in p])
        tenir = pl.get('tenir', 10)  # début ou fin du plan sans détection : on garde la position la plus proche
        k0 = 0 if ks.min() <= tenir else ks.min(); k1 = n - 1 if n - 1 - ks.max() <= tenir else ks.max()
        tout = np.arange(k0, k1 + 1)
        Qi = np.stack([np.interp(tout, ks, Q[:, i, j]) for i in range(4) for j in range(2)], 1).reshape(-1, 4, 2)
        Ql = np.array([Qi[max(0, i - 2):i + 3].mean(0) for i in range(len(Qi))], np.float32)
        for t, q in zip(tout, Ql): out[t].append(q)
    return out


def flou_norm(v, m, s):
    a = cv2.GaussianBlur(v * m, (0, 0), s); b = cv2.GaussianBlur(m.astype(np.float32), (0, 0), s)
    return a / np.maximum(b, 1e-3), b


def main():
    tex = cv2.imread(CFG['texture'])[:, :, ::-1].astype(np.float32)
    tq = np.array(CFG['tex_quad'], np.float32)
    bas = CFG.get('tex_bas', tq[2][1])
    # zone collée : du haut du quad jusqu'à "bas" (bande blanche comprise)
    zone = np.array([tq[0], tq[1], [tq[2][0], bas], [tq[3][0], bas]], np.float32)
    w0, h0 = taille(SUIVI)
    sorties = []
    for e, s in PAIRES:
        W, H = taille(e); sorties.append((e, s, W / w0))
    # surfaces de base de la texture (rose sans lettres, blanc)
    tR, tG, tB = tex[..., 0], tex[..., 1], tex[..., 2]
    t_rose = ((tR - tG) > 90).astype(np.float32)
    t_blanc = ((tex.min(-1) > 200) & (tex.max(-1) - tex.min(-1) < 30)).astype(np.float32)
    tL = tex.mean(-1)
    planches = []
    for e, s, sc in sorties:
        cmd = ['ffmpeg', '-v', 'error', '-y', '-i', e, '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-']
        W, H = taille(e)
        lec = subprocess.Popen(cmd, stdout=subprocess.PIPE)
        ecr = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}',
                                '-r', CFG.get('fps', '30'), '-i', '-', '-c:v', 'libx264', '-crf', str(CFG.get('crf', 14)),
                                '-preset', 'veryfast', '-pix_fmt', 'yuv420p', s], stdin=subprocess.PIPE)
        # homographies de tous les plans (sur la vidéo de suivi)
        par_image = {}
        for pl in CFG['plans']:
            a, b = pl['images']
            if pl.get('mode') == 'logo':
                k0 = pl['ref'] - a; imgs = lire(SUIVI, a, b); Hs = suivre(imgs, k0, pl['quad'])
                lg = cv2.imread(pl['logo'])[:, :, ::-1].astype(np.float32)
                alpha = np.clip((lg.min(-1) - 150) / 70, 0, 1)  # blanc du logo
                hL, wL = alpha.shape; src4 = np.array([[0, 0], [wL, 0], [wL, hL], [0, hL]], np.float32)
                q0 = np.array(pl['quad'], np.float32)
                for k, Hk in enumerate(Hs):
                    qk = cv2.perspectiveTransform(q0[None], Hk)[0] * sc
                    par_image.setdefault(a + k, []).append((('logo', cv2.getPerspectiveTransform(src4, qk.astype(np.float32)), alpha), pl))
                continue
            if pl.get('mode') == 'auto':
                quads = pots_auto(lire(SUIVI, a, b), pl)
                for k, qs in enumerate(quads):
                    for q in qs:
                        par_image.setdefault(a + k, []).append((cv2.getPerspectiveTransform(tq, (q * sc).astype(np.float32)), pl))
                print(f"auto {a}-{b} : {sum(len(q) for q in quads)} étiquettes trouvées sur {len(quads)} images", flush=True)
                continue
            if pl.get('mode') in ('effacer', 'bouton'):
                for k in range(a, b + 1): par_image.setdefault(k, []).append((None, pl))
                continue
            k0 = pl['ref'] - a
            imgs = lire(SUIVI, a, b)
            Hs = suivre(imgs, k0, pl['quad'])
            S = np.diag([sc, sc, 1.0])
            q0 = np.array(pl['quad'], np.float32)
            for k, Hk in enumerate(Hs):
                qk = cv2.perspectiveTransform(q0[None], Hk)[0] * sc
                Ht = cv2.getPerspectiveTransform(tq, qk.astype(np.float32))
                par_image.setdefault(a + k, []).append((Ht, pl))
        n = 0
        while True:
            buf = lec.stdout.read(W * H * 3)
            if len(buf) < W * H * 3: break
            f = np.frombuffer(buf, np.uint8).reshape(H, W, 3).copy()
            for Ht, pl in par_image.get(n, []):
                if isinstance(Ht, tuple) and Ht[0] == 'logo':
                    _, Hl, al0 = Ht
                    a_w = cv2.warpPerspective(cv2.GaussianBlur(al0, (0, 0), 0.6), Hl, (W, H), flags=cv2.INTER_AREA if True else cv2.INTER_LINEAR)
                    ff = f.astype(np.float32); Lm = cv2.GaussianBlur(ff.mean(-1), (0, 0), 6 * sc)
                    ref_l = np.percentile(Lm[a_w > 0.3], 90) if (a_w > 0.3).sum() > 10 else 150
                    ombre = np.clip(Lm / max(ref_l, 1), 0.55, 1.05)[..., None]
                    osm = cv2.dilate(os_mask(f).astype(np.uint8), np.ones((int(2 * sc) | 1,) * 2, np.uint8)).astype(np.float32)
                    am = (a_w * (1 - osm) * pl.get('opacite', 0.95))[..., None]
                    f = np.clip(ff * (1 - am) + 250 * ombre * am, 0, 255).astype(np.uint8)
                    if apercu and s == sorties[0][1] and (n - pl['images'][0]) % 6 == 0: planches.append((n, f.copy()))
                    continue
                if Ht is None:
                    f = effacer(f, pl, sc) if pl.get('mode') == 'effacer' else bouton(f, pl, sc)
                    if apercu and s == sorties[0][1] and (n - pl['images'][0]) % 6 == 0: planches.append((n, f.copy()))
                    continue
                # texture réduite à peu près à la taille finale (anti-crénelage), puis déformée
                coins = cv2.perspectiveTransform(zone[None], Ht)[0]
                larg = np.linalg.norm(coins[1] - coins[0]); r = max(0.05, min(1.0, 1.3 * larg / (zone[1][0] - zone[0][0])))
                Sm = np.diag([r, r, 1.0]).astype(np.float64)
                small = cv2.resize(tex, None, fx=r, fy=r, interpolation=cv2.INTER_AREA)
                Hr = Ht @ np.linalg.inv(Sm)
                wt = cv2.warpPerspective(small, Hr, (W, H), flags=cv2.INTER_LINEAR)
                m_zone = np.zeros((H, W), np.uint8); cv2.fillConvexPoly(m_zone, coins.astype(np.int32), 255)
                m_zone = cv2.erode(m_zone, np.ones((max(1, int(2 * sc)) | 1,) * 2, np.uint8)).astype(np.float32) / 255
                wr = cv2.warpPerspective(cv2.resize(t_rose, None, fx=r, fy=r, interpolation=cv2.INTER_AREA), Hr, (W, H))
                wb = cv2.warpPerspective(cv2.resize(t_blanc, None, fx=r, fy=r, interpolation=cv2.INTER_AREA), Hr, (W, H))
                wL = cv2.warpPerspective(cv2.resize(tL, None, fx=r, fy=r, interpolation=cv2.INTER_AREA), Hr, (W, H))
                ff = f.astype(np.float32); sR, sG, sB = ff[..., 0], ff[..., 1], ff[..., 2]
                s_rose = ((sR - sG) > 70).astype(np.float32) * (m_zone > 0)
                s_blanc = ((ff.min(-1) > 150) & (ff.max(-1) - ff.min(-1) < 35)).astype(np.float32) * (m_zone > 0)
                sL = ff.mean(-1)
                sig = 5 * sc
                # éclairage : rapport (pot d'origine / photo), sur le rose et sur le blanc séparément
                Lsr, cr = flou_norm(sL, s_rose, sig); Ltr, _ = flou_norm(wL, wr, sig)
                Lsb, cb = flou_norm(sL, s_blanc, sig); Ltb, _ = flou_norm(wL, wb, sig)
                rr = np.clip(Lsr / np.maximum(Ltr, 1), 0.4, 1.6); rb = np.clip(Lsb / np.maximum(Ltb, 1), 0.4, 1.3)
                # là où il manque de la mesure, prendre la médiane
                med_r = np.median(rr[s_rose > 0]) if s_rose.sum() > 20 else 1.0
                med_b = np.median(rb[s_blanc > 0]) if s_blanc.sum() > 20 else med_r
                rr = np.where(cr > 0.05, rr, med_r); rb = np.where(cb > 0.05, rb, med_b)
                tb = np.clip(wb, 0, 1)
                gain = rr * (1 - tb) + rb * tb
                new = np.clip(wt * gain[..., None], 0, 255)
                new = cv2.GaussianBlur(new, (0, 0), 0.5 * sc)
                # doigts devant : on garde l'original
                osm = os_mask(f).astype(np.uint8)
                osm = cv2.dilate(osm, np.ones((int(2 * sc) | 1,) * 2, np.uint8)).astype(np.float32)
                if pl.get('clip'):
                    mc = np.zeros((H, W), np.uint8); cv2.fillPoly(mc, [(np.array(pl['clip']) * sc).astype(np.int32)], 1)
                    m_zone = m_zone * mc
                al = cv2.GaussianBlur(m_zone * (1 - osm), (0, 0), 0.7 * sc)[..., None]
                f = (ff * (1 - al) + new * al).astype(np.uint8)
                if apercu and s == sorties[0][1] and (n - pl['images'][0]) % 6 == 0:
                    planches.append((n, f.copy()))
            ecr.stdin.write(f.tobytes()); n += 1
        ecr.stdin.close(); ecr.wait(); lec.wait()
        print('écrit', s, n, 'images')
    if apercu and planches:
        ims = [cv2.resize(p[1], (240, int(240 * p[1].shape[0] / p[1].shape[1]))) for p in planches[:24]]
        while len(ims) % 6: ims.append(np.zeros_like(ims[0]))
        rows = [np.hstack(ims[i:i + 6]) for i in range(0, len(ims), 6)]
        cv2.imwrite(apercu, np.vstack(rows)[:, :, ::-1])


main()
