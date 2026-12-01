"""Refait les mots traduits à la craie DIRECTEMENT sur la base 1080 (après l'IA de netteté), texte net à la taille finale.
Corrige les défauts de craie_flacon.py :
  - dernière lettre jamais écrite (progression qui n'atteignait pas 100 %) -> progression ramenée à son maximum ;
  - restes des lettres d'origine le long des barres / croix -> tout le cadre du mot est repeint (tableau reconstitué),
    seules les barres DÉJÀ tracées à cette image sont gardées (repérées sur la source, hors lettres) ;
  - « 1 » qui se lit « I » avec cette police -> un « 1 » avec son petit drapeau.
L'analyse (cadre, angle, taille, progression de l'écriture, barres) reprend celle de craie_flacon.py, sur la source 720.
Usage : python3 craie_1080.py <craie_flacon.json> <source_720.mp4> <base_1080.mp4> <sortie.mp4> [--zones vmake_zones.json] [--test n1,n2 --dossier D] [--seuls i,j] [--coller autre_base.mp4]
  --zones : rectangles des sous-titres d'origine (jamais repris de la source quand on répare la main).
  --test : écrit, pour ces images, le cadre de chaque mot avant (haut) / après (bas) : TOUJOURS regarder la fin de chaque plan ET un moment de l'écriture.
  --coller : traite <base_1080> mais colle seulement les mots refaits dans <autre_base> (pour refaire quelques mots sans tout recalculer).
  --plage a-b : sortir seulement les images a à b-1 (calcul en 3 morceaux en même temps, puis ffmpeg -f concat -c copy)."""
import json, subprocess, sys, argparse
import numpy as np
from scipy import ndimage as nd
from PIL import Image, ImageDraw, ImageFont

ap = argparse.ArgumentParser(); ap.add_argument('cfg'); ap.add_argument('source'); ap.add_argument('base'); ap.add_argument('sortie')
ap.add_argument('--test'); ap.add_argument('--dossier', default='.'); ap.add_argument('--seuls')
ap.add_argument('--coller'); ap.add_argument('--grain', action='store_true', help='ancien rendu granuleux et adouci (avant le 01/12/2026)'); ap.add_argument('--zones'); ap.add_argument('--plage'); ap.add_argument('--police', default=__file__.replace('craie-tableau/craie_1080.py', 'polices/ArchitectsDaughter-Regular.ttf')); A = ap.parse_args()
A.net = not A.grain   # par défaut : texte NET (dessiné 3x plus grand puis réduit, grain très léger), comme les mots d'origine

# analyse de craie_flacon.py (sans lancer son main)
_code = open(__file__.replace('craie_1080.py', 'craie_flacon.py')).read().rsplit('\nmain()', 1)[0]
sys.argv = ['craie_flacon.py', A.cfg, A.source + ':/dev/null']
_g = {'__name__': 'craie_flacon'}; exec(compile(_code, 'craie_flacon.py', 'exec'), _g)
Mot, craie, main_bras = _g['Mot'], _g['craie'], _g['main_bras']
ZONES = {int(k_): v for k_, v in json.load(open(A.zones))['zones'].items()} if A.zones else {}
CFG = _g['CFG']; CRAIE = np.array([233, 236, 229], np.float32)
K = 1.5; W, H = 1080, 1920


def drapeau_un(dr, x, ytop, f, s, cap, coul=255):
    """ajoute un petit drapeau en haut à gauche de chaque « 1 » (sinon il se lit « I »)"""
    ep = max(2, int(round(cap * 0.11)))
    for i, ch in enumerate(s):
        if ch != '1': continue
        bb = f.getbbox(s[:i + 1]); b0 = f.getbbox('1')
        xg = x + f.getlength(s[:i]) + (b0[0] + b0[2]) / 2  # centre du trait
        dr.line([(xg - cap * 0.30, ytop + cap * 0.30), (xg, ytop + cap * 0.02)], fill=coul, width=ep)


def calque_1080(m, c, shK):
    """refait texte_calque de craie_flacon à l'échelle K : renvoie alpha et ordre sur le cadre 1080"""
    lettres = m.lettres
    pts = np.argwhere(lettres).astype(np.float32); cen = pts.mean(0)
    ang = np.radians(m.angle); ca, sa = np.cos(ang), np.sin(ang)
    u = (pts[:, 1] - cen[1]) * ca + (pts[:, 0] - cen[0]) * sa
    v = -(pts[:, 1] - cen[1]) * sa + (pts[:, 0] - cen[0]) * ca
    umin, umax = np.percentile(u, [0.5, 99.5]); vmin, vmax = np.percentile(v, [1, 99])
    SS = 3 if A.net else 1; KR = K * SS   # rendu sur-échantillonné
    lignes = c['texte'].split('\n'); nl = len(lignes); haut = vmax - vmin
    ref = ImageFont.truetype(A.police, 100); bb = ref.getbbox('H'); cap100 = bb[3] - bb[1]
    interl = c.get('interligne', 1.35); hl = haut / (nl + (nl - 1) * (interl - 1))
    taille = max(10, int(100 * hl * c.get('echelle', 1.0) / cap100)); larg_max = (umax - umin) * c.get('debord', 1.12)
    while True:
        f = ImageFont.truetype(A.police, taille); lw = [f.getbbox(l)[2] - f.getbbox(l)[0] for l in lignes]
        if max(lw) <= larg_max or taille <= 10: break
        taille -= 1
    # rendu à l'échelle K (mêmes positions que craie_flacon, en unités 720)
    fK = ImageFont.truetype(A.police, int(round(taille * KR)))
    f = ImageFont.truetype(A.police, taille); capb = f.getbbox('H'); cap = capb[3] - capb[1]
    pas = cap * interl; bloc_h = cap + pas * (nl - 1); bw = max(lw); cw, ch = int(bw + 40), int(bloc_h + 60)
    calque = Image.new('L', (int(cw * KR), int(ch * KR)), 0); dr = ImageDraw.Draw(calque)
    ordre = np.zeros((int(ch * KR), int(cw * KR)), np.float32); total = sum(lw); deja = 0
    capbK = fK.getbbox('H'); capK = capbK[3] - capbK[1]
    for i, l in enumerate(lignes):
        al = c.get('align', 'centre')
        x = 20 + (bw - lw[i]) * (0.5 if al == 'centre' else (1.0 if al == 'droite' else 0.0)) - f.getbbox(l)[0]
        ytop = 30 + i * pas
        xK = x * KR; yK = ytop * KR
        dr.text((xK, yK - capbK[1]), l, font=fK, fill=255, stroke_width=(1 if taille * K >= 50 else 0) * SS, stroke_fill=255)
        drapeau_un(dr, xK, yK, fK, l, capK)
        y0, y1 = int((ytop - cap * 0.45) * KR), int((ytop + cap * 1.45) * KR)
        xs = np.arange(int(cw * KR)) / KR
        ordre[max(0, y0):min(int(ch * KR), y1), :] = np.clip((deja + (xs - x)) / total, 0, 1)[None, :]
        deja += lw[i]
    a = np.array(calque, np.float32) / 255
    rng = np.random.default_rng(len(c['texte']))
    if A.net:   # grain très léger (les lettres d'origine sont nettes et pleines), anti-crénelage seulement
        tex = np.clip(0.94 + 0.06 * nd.gaussian_filter(rng.standard_normal(a.shape), 0.9 * KR) * 2.2, 0.82, 1.0)
        a = nd.gaussian_filter(a, 0.5 * SS) * tex
    else:
        tex = np.clip(0.80 + 0.22 * nd.gaussian_filter(rng.standard_normal(a.shape), 0.9 * K) * 2.2, 0.45, 1.0)
        a = nd.gaussian_filter(a, 0.45 * K) * tex
    uc = (umin + umax) / 2; vc = (vmin + vmax) / 2
    hK, wK = shK
    yy, xx = np.mgrid[0:hK, 0:wK].astype(np.float32); yy /= K; xx /= K
    du = (xx - cen[1]) * ca + (yy - cen[0]) * sa - uc
    dv = -(xx - cen[1]) * sa + (yy - cen[0]) * ca - vc
    cx = (20 + bw / 2 + du + c.get('decalage', [0, 0])[0]) * KR + (SS - 1) / 2; cy = (30 + bloc_h / 2 + dv + c.get('decalage', [0, 0])[1]) * KR + (SS - 1) / 2
    return nd.map_coordinates(a, [cy, cx], order=1, cval=0), nd.map_coordinates(ordre, [cy, cx], order=0, cval=1)


def lire(v, n, taille):
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', v, '-vf', f"select='eq(n\\,{n})'", '-frames:v', '1', '-fps_mode', 'passthrough',
                          '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], capture_output=True).stdout
    return np.frombuffer(raw, np.uint8).reshape(taille[1], taille[0], 3).copy()


def agrandir(mask, shape):
    return np.array(Image.fromarray(mask.astype(np.uint8) * 255).resize((shape[1], shape[0]), Image.BILINEAR)) > 127


def remplir_tableau(reg, ok):
    """tableau reconstitué là où ok est faux : moyenne des pixels sûrs, de la plus fine échelle disponible à la plus large"""
    x = reg.astype(np.float32); okf = ok.astype(np.float32); est = np.zeros_like(x); fait = np.zeros(ok.shape, bool)
    for s in (6, 12, 24, 48, 96):
        num = nd.gaussian_filter(x * okf[..., None], (s, s, 0)); den = nd.gaussian_filter(okf, s)
        prend = (den > 0.12) & ~fait
        est[prend] = num[prend] / den[prend][..., None]; fait |= prend
    est[~fait] = x[ok].mean(0) if ok.any() else x.mean((0, 1))
    return est


class Mot1080:
    def __init__(s, c):
        s.c = c; s.m = Mot(c); m = s.m
        s.vide = m.vide
        if s.vide: return
        x0, y0, x1, y1 = m.box; s.boxK = tuple(int(round(v * K)) for v in m.box)
        s.shK = (s.boxK[3] - s.boxK[1], s.boxK[2] - s.boxK[0])
        poly = c.get('poly') or [[c['rect'][0], c['rect'][1]], [c['rect'][2], c['rect'][1]], [c['rect'][2], c['rect'][3]], [c['rect'][0], c['rect'][3]]]
        im = Image.new('L', (s.shK[1], s.shK[0]), 0)
        ImageDraw.Draw(im).polygon([((px - x0) * K, (py - y0) * K) for px, py in poly], fill=1)
        P = np.array(im, bool)
        s.lettresK = agrandir(nd.binary_dilation(m.lettres, iterations=1), s.shK)
        # zone repeinte : le cadre du mot + les lettres d'origine qui en dépassent un peu
        s.Pe = nd.binary_dilation(P, iterations=6) | nd.binary_dilation(s.lettresK, iterations=6)
        # barres / croix : bande étroite autour de chaque ligne trouvée
        s.ligne = np.zeros(s.shK, bool)
        yy, xx = np.mgrid[0:s.shK[0], 0:s.shK[1]].astype(np.float32) / K
        lt = getattr(m, 'lignes_trouvees', [])
        if lt:
            # une seule ligne par direction (les autres sont des doublons de la même barre), recalée sur les pixels de craie
            fin = lire(A.source, m.b - 3, (720, 1280))[y0:y1, x0:x1]
            C = craie(fin, m.sc) & ~main_bras(fin)
            hh7, ww7 = C.shape; y7, x7 = np.mgrid[0:hh7, 0:ww7].astype(np.float32)
            gardes = []
            for deg, off in lt:
                if all(abs(deg - g) >= 20 for g in gardes): gardes.append(deg)
            s.lignes_fines = []
            for deg in gardes:
                off = [o for d_, o in lt if d_ == deg][0]
                th = np.radians(deg); nx, ny, cc = -np.sin(th), np.cos(th), off
                for tol in (8, 5, 3.5):
                    d = nx * x7 + ny * y7 - cc; sel = C & (np.abs(d) < tol)
                    if sel.sum() < 30: break
                    pts = np.stack([x7[sel], y7[sel]], 1); mu = pts.mean(0)
                    ev, evec = np.linalg.eigh(np.cov((pts - mu).T)); nrm = evec[:, 0]
                    nx, ny = float(nrm[0]), float(nrm[1]); cc = float(nx * mu[0] + ny * mu[1])
                # vraie barre = trait de craie continu (trous de 3 px au plus) sur au moins 60 px ; sinon c'est le haut des lettres
                tx, ty = -ny, nx; L = float(np.hypot(hh7, ww7)); ts = np.arange(-L, L, 1.0)
                px_ = np.round(cc * nx + ts * tx).astype(int); py_ = np.round(cc * ny + ts * ty).astype(int)
                dans = (px_ >= 0) & (px_ < ww7) & (py_ >= 0) & (py_ < hh7)
                Cd = nd.binary_dilation(C, iterations=1); hit = np.zeros(len(ts), bool); hit[dans] = Cd[py_[dans], px_[dans]]
                best = run = trou = 0
                for hv in hit:
                    if hv: run += 1 + trou; trou = 0
                    elif run:
                        trou += 1
                        if trou > 3: run = trou = 0
                    best = max(best, run)
                if best < 60: print(f'     barre écartée ({deg}°, {best} px continus)'); continue
                s.lignes_fines.append((round(nx, 3), round(ny, 3), round(cc, 1), best))
                s.ligne |= np.abs(nx * xx + ny * yy - cc) < 3.0
        s.ligne &= s.Pe
        # progression : ramenée à son maximum (sinon la dernière lettre n'apparaît jamais)
        p = m.p.copy()
        if not c.get('deja_ecrit') and p.max() > 0.3:
            p = np.clip(p / p.max(), 0, 1)
            p = np.maximum.accumulate(p)  # une lettre écrite ne s'efface pas
        s.p = p
        s.alpha, s.ordre = calque_1080(m, c, s.shK)
        s.Pe |= nd.binary_dilation(s.alpha > 0.05, iterations=5)   # le nouveau texte peut dépasser l'ancien (drapeau du « 1 »)
        print(f"     -> 1080 : barres {getattr(s, 'lignes_fines', [])}, écrit en entier à l'image {m.a + int(np.argmax(s.p >= 0.999)) if (s.p >= 0.999).any() else '—'}")

    def appliquer(s, k, img, srcimg):
        """img : image 1080 (uint8, modifiée) ; srcimg : image source 720 (uint8)"""
        if s.vide: return
        bx0, by0, bx1, by1 = s.boxK; x0, y0, x1, y1 = s.m.box
        reg = img[by0:by1, bx0:bx1]; hh, ww = reg.shape[:2]
        petit = np.array(Image.fromarray(reg).resize((x1 - x0, y1 - y0), Image.BILINEAR))
        main = agrandir(main_bras(petit), (hh, ww))
        # main + bâton de craie vus sur la SOURCE (l'ancienne méthode a pu les abîmer dans la base)
        srcb = srcimg[y0:y1, x0:x1]; hs = main_bras(srcb); Cs = craie(srcb, s.m.sc)
        lab, nlab = nd.label(Cs); baton7 = np.zeros(hs.shape, bool)
        if nlab:
            ids = np.unique(lab[nd.binary_dilation(hs, iterations=2) & (lab > 0)])
            for i in ids:
                comp = lab == i
                if (comp & s.m.lettres).sum() < 0.5 * comp.sum(): baton7 |= comp
            # le bâton touche parfois un mot ou une barre : on ne garde que ce qui est près de la main, hors lettres et barres d'origine
            baton_rep = baton7 & nd.binary_dilation(hs, iterations=30) & ~nd.binary_dilation(s.m.lettres, iterations=1) & ~s.m.bande
            baton7 &= nd.binary_dilation(hs, iterations=8) & ~s.m.bande
        else:
            baton_rep = baton7
        st = np.zeros(hs.shape, bool)   # sous-titres d'origine sur la source : jamais repris
        for zx0, zy0, zx1, zy1 in ZONES.get(s.m.a + k, []):
            st[max(0, zy0 - y0 - 10):max(0, zy1 - y0 + 10), max(0, zx0 - x0 - 10):max(0, zx1 - x0 + 10)] = True
        HM = agrandir(nd.binary_dilation(hs | baton7, iterations=1) & ~st, (hh, ww))
        su = np.array(Image.fromarray(srcb).resize((ww, hh), Image.BICUBIC), np.float32)
        lb_ = reg.astype(np.float32).mean(-1)
        sf = su.astype(np.int16); peau = (sf[..., 0] - sf[..., 1] > 25) & (sf[..., 1] - sf[..., 2] > 8) & (sf[..., 0] > 110)
        BR = agrandir(baton_rep & ~st, (hh, ww))
        HS = agrandir(hs & ~st, (hh, ww))
        trou = nd.binary_dilation(HS, iterations=6) & (su.mean(-1) - lb_ > 60)   # trou sombre dans la main ou le bâton
        rep = nd.binary_dilation((((HM & peau) | BR) & (np.abs(lb_ - su.mean(-1)) > 35)) | trou, iterations=2)   # doigts et bâton abîmés
        if rep.any():
            t = nd.gaussian_filter(rep.astype(np.float32), 1.0)[..., None]
            reg[:] = np.clip(reg * (1 - t) + su * t, 0, 255).astype(np.uint8)
        # une tache sombre de la base n'est pas une manche si elle ne touche pas la main vue sur la source
        lab_, n_ = nd.label(main)
        if n_:
            ids_ = np.unique(lab_[nd.binary_dilation(HM, iterations=40) & (lab_ > 0)])
            main = np.isin(lab_, ids_)
        main = main | HM
        Pe = s.Pe[:hh, :ww]
        # barres déjà tracées : vues sur la source hors lettres, prolongées sur les croisements
        lig = np.zeros((hh, ww), bool)
        if s.ligne.any():
            cs = agrandir(craie(srcimg[y0:y1, x0:x1], s.m.sc), (hh, ww))
            vu = s.ligne[:hh, :ww] & cs & ~nd.binary_dilation(s.lettresK[:hh, :ww], iterations=3)
            lig = s.ligne[:hh, :ww] & nd.binary_dilation(vu, iterations=9) & craie(reg, 100)
        # à effacer : seulement ce qui n'est pas du tableau (craie, restes clairs ou sombres) ; ailleurs on garde le vrai tableau
        g = reg.astype(np.float32); lum = g.mean(-1)
        q = lum[::4, ::4]; fq = nd.percentile_filter(q, 30, size=21)
        floc = np.array(Image.fromarray(fq.astype(np.float32)).resize((ww, hh), Image.BILINEAR))
        baton = craie(reg, 100) & nd.binary_dilation(main, iterations=14)   # le bâton de craie dans la main
        tableau = np.median(lum[~Pe & ~main]) if (~Pe & ~main).sum() > 100 else np.median(lum)
        pres = nd.binary_dilation(main, iterations=20)   # près de la main : on garde la base telle quelle (bâton, ombres, lettre en cours)
        cb = craie(reg, 100); lb2, nb2 = nd.label(cb)
        if nb2:   # le bâton entier (trait de craie qui touche la main)
            ids2 = np.unique(lb2[nd.binary_dilation(main, iterations=2) & (lb2 > 0)])
            pres |= nd.binary_dilation(np.isin(lb2, ids2) & nd.binary_dilation(main, iterations=60), iterations=3)
        E = nd.binary_dilation((lum > floc + 18) | (lum < floc - 16) | (lum < 0.6 * tableau), iterations=3) & Pe & ~pres & ~lig
        ok = ~E & ~main & ~nd.binary_dilation(craie(reg, 100), iterations=2)
        fond = np.where(E[..., None], remplir_tableau(reg, ok), g)
        # grain du tableau
        hp = g - nd.gaussian_filter(g, (3, 3, 0))
        sd = float(np.std(hp[ok])) if ok.sum() > 200 else 3.0
        rng = np.random.default_rng(1000 + k)
        fond = fond + (nd.gaussian_filter(rng.standard_normal((hh, ww)), 0.8 * K)[..., None] * sd * 1.4) * nd.gaussian_filter(E.astype(np.float32), 1.5)[..., None]
        pk = s.p[k] if k < len(s.p) else 1.0
        a = s.alpha[:hh, :ww] * (s.ordre[:hh, :ww] <= pk)
        new = fond * (1 - a[..., None]) + CRAIE * a[..., None]
        # on garde la main et les barres tracées
        garde = nd.gaussian_filter((pres | lig).astype(np.float32), 3.0)
        bord = nd.gaussian_filter(Pe.astype(np.float32), 2.0)
        w = (bord * (1 - garde))[..., None]
        reg[:] = np.clip(g * (1 - w) + new * w, 0, 255).astype(np.uint8)


mots = []
seuls = set(int(v) for v in A.seuls.split(',')) if A.seuls else None
print('analyse des mots :')
for i, c in enumerate(CFG['mots']):
    if seuls is not None and i not in seuls: continue
    mots.append(Mot1080(c))


if A.test:
    for n in [int(v) for v in A.test.split(',')]:
        b = lire(A.base, n, (W, H)); avant = b.copy(); s = lire(A.source, n, (720, 1280))
        act = [m for m in mots if m.m.a <= n <= m.m.b and not m.vide]
        for m in act: m.appliquer(n - m.m.a, b, s)
        for j, m in enumerate(act):
            bx0, by0, bx1, by1 = m.boxK
            Image.fromarray(np.vstack([avant[by0:by1, bx0:bx1], b[by0:by1, bx0:bx1]])).save(f'{A.dossier}/c{n}_{j}.png')
        print(n, len(act), 'mots')
    sys.exit()

P0, P1 = (int(v) for v in A.plage.split('-')) if A.plage else (0, 10 ** 7)
sel = ['-vf', f"select='between(n\\,{P0}\\,{P1 - 1})'", '-fps_mode', 'passthrough'] if A.plage else []
lb = subprocess.Popen(['ffmpeg', '-v', 'error', '-i', A.base] + sel + ['-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], stdout=subprocess.PIPE)
lc = subprocess.Popen(['ffmpeg', '-v', 'error', '-i', A.coller] + sel + ['-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], stdout=subprocess.PIPE) if A.coller else None
ls = subprocess.Popen(['ffmpeg', '-v', 'error', '-i', A.source] + sel + ['-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], stdout=subprocess.PIPE)
ec = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', '24', '-i', '-',
                      '-c:v', 'libx264', '-qp', '0', '-preset', 'ultrafast', '-pix_fmt', 'yuv444p', A.sortie], stdin=subprocess.PIPE)
n = P0; faits = 0
while True:
    x = lb.stdout.read(W * H * 3); sbuf = ls.stdout.read(720 * 1280 * 3)
    if len(x) < W * H * 3: break
    cbuf = lc.stdout.read(W * H * 3) if lc else None
    act = [m for m in mots if m.m.a <= n <= m.m.b and not m.vide]
    if act and len(sbuf) == 720 * 1280 * 3:
        img = np.frombuffer(x, np.uint8).reshape(H, W, 3).copy(); s = np.frombuffer(sbuf, np.uint8).reshape(1280, 720, 3)
        for m in act: m.appliquer(n - m.m.a, img, s)
        if lc:
            dst = np.frombuffer(cbuf, np.uint8).reshape(H, W, 3).copy()
            for m in act:
                bx0, by0, bx1, by1 = m.boxK; hh, ww = by1 - by0, bx1 - bx0
                a = nd.gaussian_filter(nd.binary_dilation(m.Pe[:hh, :ww], iterations=4).astype(np.float32), 2)[..., None]
                dst[by0:by1, bx0:bx1] = np.clip(dst[by0:by1, bx0:bx1] * (1 - a) + img[by0:by1, bx0:bx1] * a, 0, 255).astype(np.uint8)
            img = dst
        x = img.tobytes(); faits += 1
    elif lc:
        x = cbuf
    ec.stdin.write(x); n += 1
ec.stdin.close(); ec.wait()
print(f'{A.sortie} : {n} images, {faits} avec mots refaits')
