"""Refaire l'image d'une vidéo finie à partir d'une meilleure source, sans rien perdre du travail fait dessus.
Usage : python3 composer_hd_levres.py <base_hd_ia.mp4> <finie.mp4> <sortie.mp4> [--debut-finie N] [--images K] [--seuil 14] [--marge 10] [--plume 6]
                               [--plans-finie a-b,c-d] [--apercu i,j --dossier-apercu dir] [--masques dir]
- base_hd_ia : la source HD passée à l'IA de netteté, même taille et mêmes images que la finie (même cadence, alignée image par image).
- finie : la vidéo déjà livrée (sous-titres, fonds sombres, textes refaits, produit, fin…).
- Pour chaque image : partout où la finie diffère VRAIMENT de la base HD (comparaison floue, donc pas les petits détails),
  c'est un ajout (sous-titre, fond, texte, ancien sous-titre effacé) : on garde la finie ; ailleurs, on prend la HD.
  Masque élargi (--marge px), bords adoucis (--plume px), stable dans le temps (max sur 5 images).
- --plans-finie : images de la finie gardées en entier (plans où beaucoup de choses ont été refaites : écrans de téléphone…).
- Lèvres (outils/levres-ia) : --base-levres levres_ia.mp4 --levres-images images.json (sortie de ia_bouche_seule.py) : sur ces images,
  la base est remplacée par la base avec la bouche refaite ; le reste (sous-titres, karaoké, plans refaits) ne change pas.
  --levres-retour a-b : la bouche refaite revient en fondu vers celle d'origine de a à b (fin de réplique dans un fondu au noir :
  MuseTalk y laisse une tache sombre au coin de la bouche, MYBEET 9155-9158, 03/12/2026).
- Vidéo longue : un segment de 1000 images à la fois (--debut-finie, --images, --muet), 2 segments en même temps, puis assemblage
  (concat ffmpeg + son) et outils/son/niveau.sh.
- Une seule compression (crf 18) ; le son de la finie est recopié (même passage)."""
import argparse, subprocess, collections, os, numpy as np, cv2, json
P = argparse.ArgumentParser()
P.add_argument('base'); P.add_argument('finie'); P.add_argument('sortie')
P.add_argument('--debut-finie', type=int, default=0); P.add_argument('--images', type=int, default=0)
P.add_argument('--seuil', type=float, default=14); P.add_argument('--marge', type=int, default=10); P.add_argument('--plume', type=int, default=6)
P.add_argument('--plans-finie', default=''); P.add_argument('--apercu', default=''); P.add_argument('--dossier-apercu', default='')
P.add_argument('--masques', default=''); P.add_argument('--grand', type=int, default=800)
P.add_argument('--zones', default='1050,1650,180,1780', help='bande des textes y0,y1 ; haut ; bas (en 1080x1920)'); P.add_argument('--crf', default='18')
P.add_argument('--karaoke', default='', help='plan.json de karaoke_plan.py : mot dit en couleur, fond sombre derrière les titres')
P.add_argument('--couleur', default='216,27,96'); P.add_argument('--titre-boite', default='300,1110,780,1250'); P.add_argument('--titre-rayon', type=int, default=28)
P.add_argument('--titre-opacite', type=float, default=0.8); P.add_argument('--titre-marge-s', type=float, default=1.0)
P.add_argument('--remplacer-finie', default='', help='dossier de fNNNNN.png : images de la finie corrigées (ex. fondus où l\'ancien texte se voyait)')
P.add_argument('--base-levres', default='', help="vidéo IA des images avec lèvres (seulement les images des passages, dans l'ordre)")
P.add_argument('--levres-images', default='', help='json : liste triée des numéros d\'image de --base-levres (temps de la finie)')
P.add_argument('--levres-retour', default='', help="a-b[,c-d] : la bouche lèvres revient en fondu vers la bouche d'origine de a à b, puis bouche d'origine jusqu'à la fin du passage (fin de réplique dans un fondu au noir : MYBEET 9151-9156)")
P.add_argument('--muet', action='store_true', help='image seule (morceaux assemblés ensuite)'); P.add_argument('--audio', default='', help='piste son corrigée (même minutage que la finie) à la place du son de la finie')
A = P.parse_args()
W, H = 1080, 1920; w, h = 270, 480; FS = W * H * 3
_z = [int(v) // 4 for v in A.zones.split(',')]; Z_BANDE = (_z[0], _z[1]); Z_HAUT = _z[2]; Z_BAS = _z[3]
r = json.loads(subprocess.run(['ffprobe', '-v', 'error', '-select_streams', 'v', '-show_entries', 'stream=r_frame_rate', '-of', 'json', A.finie], capture_output=True, text=True).stdout)['streams'][0]['r_frame_rate']
num, den = map(int, r.split('/')); FPS = num / den
plans = [tuple(map(int, p.split('-'))) for p in A.plans_finie.split(',') if p]
apercu = set(int(x) for x in A.apercu.split(',') if x)
if A.dossier_apercu: os.makedirs(A.dossier_apercu, exist_ok=True)
if A.masques: os.makedirs(A.masques, exist_ok=True)
def lecteur(v, debut=0):
    vf = f"select='gte(n\\,{debut})'" if debut else 'null'
    p = subprocess.Popen(['ffmpeg', '-v', 'error', '-i', v, '-vf', vf, '-vsync', '0', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], stdout=subprocess.PIPE, bufsize=FS * 2)
    while True:
        b = p.stdout.read(FS)
        if len(b) < FS: return
        yield np.frombuffer(b, np.uint8).reshape(H, W, 3)
t0 = A.debut_finie / FPS
nb = A.images
cmd = ['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', r, '-i', '-',
       '-ss', f'{t0:.6f}'] + (['-t', f'{nb / FPS:.6f}'] if nb else []) + ['-i', A.audio or A.finie, '-map', '0:v', '-map', '1:a?'] + (['-c:a', 'aac', '-b:a', '256k'] if A.audio else ['-c:a', 'copy']) + ['-shortest',
       '-c:v', 'libx264', '-preset', 'slow', '-crf', A.crf, '-profile:v', 'high', '-pix_fmt', 'yuv420p', '-movflags', '+faststart', A.sortie]
if A.muet:
    cmd = ['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', r, '-i', '-',
           '-c:v', 'libx264', '-preset', 'slow', '-crf', A.crf, '-profile:v', 'high', '-pix_fmt', 'yuv420p', A.sortie]
wr = subprocess.Popen(cmd, stdin=subprocess.PIPE)
K = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (3, 3))
LUM = np.array([0.299, 0.587, 0.114], np.float32); COUL = np.array(list(map(int, A.couleur.split(','))), np.float32)
PAR_IMAGE, TIT, PRES_TITRE, LETTRES = {}, {}, set(), {}
bx0, by0, bx1, by1 = map(int, A.titre_boite.split(','))
_m = np.zeros(((by1 - by0) * 4, (bx1 - bx0) * 4), np.uint8); R4 = A.titre_rayon * 4; hh, ww_ = _m.shape
cv2.rectangle(_m, (R4, 0), (ww_ - R4, hh), 255, -1); cv2.rectangle(_m, (0, R4), (ww_, hh - R4), 255, -1)
for cx, cy in [(R4, R4), (ww_ - R4, R4), (R4, hh - R4), (ww_ - R4, hh - R4)]: cv2.circle(_m, (cx, cy), R4, 255, -1)
BOITE = cv2.resize(_m, (bx1 - bx0, by1 - by0), interpolation=cv2.INTER_AREA).astype(np.float32) / 255
def image_finie(k):
    b_ = subprocess.run(['ffmpeg', '-v', 'error', '-i', A.finie, '-vf', f"select=eq(n\\,{k}),crop={bx1-bx0}:{by1-by0}:{bx0}:{by0}", '-vframes', '1', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], capture_output=True).stdout
    return np.frombuffer(b_, np.uint8).reshape(by1 - by0, bx1 - bx0, 3)
if A.karaoke:
    KAR = json.load(open(A.karaoke))
    for s_ in KAR['sous_titres']:
        for k in range(s_['debut'], s_['fin'] + 1): PAR_IMAGE[k] = s_
    TIT = {int(k): v for k, v in KAR['titres'].items()}
    if TIT:
        PLATEAU = float(np.percentile(list(TIT.values()), 90)); mg = int(A.titre_marge_s * FPS)
        ks = sorted(TIT); runs = [[ks[0]]]
        for k in ks[1:]:
            if k - runs[-1][-1] > 5: runs.append([k])
            else: runs[-1].append(k)
        runs = [r_ for r_ in runs if len(r_) >= 30]  # vrais titres seulement (pas un gros texte qui passe une seconde)
        TIT = {k: TIT[k] for r_ in runs for k in r_}
        fin_seg = A.debut_finie + A.images if A.images else 10 ** 9
        runs = [r_ for r_ in runs if r_[-1] + mg >= A.debut_finie and r_[0] - mg < fin_seg]  # seulement les titres de ce passage
        for run in runs:
            for k in range(run[0] - mg, run[-1] + mg + 1): PRES_TITRE.add(k)
            kmax = max(run, key=lambda k: TIT[k]); im = image_finie(kmax).astype(np.int32)
            lum = (299 * im[..., 0] + 587 * im[..., 1] + 114 * im[..., 2]) // 1000; sat = im.max(-1) - im.min(-1)
            t_ = ((lum > 190) & (sat < 50)).astype(np.uint8); nl, lab, st, _ = cv2.connectedComponentsWithStats(t_, connectivity=8)
            L = np.zeros(t_.shape, np.uint8)
            for i in range(1, nl):
                if st[i][3] >= 40: L[lab == i] = 1
            L = cv2.dilate(L, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5)))
            L = cv2.GaussianBlur(L.astype(np.float32), (0, 0), 1)
            for k in range(run[0] - mg, run[-1] + mg + 1): LETTRES[k] = L
            print(f'titre images {run[0]}-{run[-1]} (le plus blanc : {kmax}, {int((L > 0.5).sum())} px de lettres)')
def dans_fond(out, x0, y0, x1, y1, m=40):
    """1 dans le fond sombre du sous-titre (lettres comprises), 0 ailleurs : le fond = grande zone sombre, les lettres = ses trous."""
    X0, Y0, X1, Y1 = max(0, x0 - m), max(0, y0 - m), min(W, x1 + m), min(H, y1 + m)
    sombre = ((out[Y0:Y1, X0:X1].astype(np.float32) @ LUM) < 75).astype(np.uint8)
    k, lab, st, _ = cv2.connectedComponentsWithStats(sombre, connectivity=8)
    grands = [i for i in range(1, k) if st[i, 4] >= 3000]
    if not grands: return np.zeros((y1 - y0, x1 - x0), np.float32)
    fond = np.isin(lab, grands)
    k2, lab2, _, _ = cv2.connectedComponentsWithStats((~fond).astype(np.uint8), connectivity=4)
    bord = np.unique(np.concatenate([lab2[0], lab2[-1], lab2[:, 0], lab2[:, -1]]))
    dedans = fond | ((lab2 > 0) & ~np.isin(lab2, bord))
    return dedans[y0 - Y0:y1 - Y0, x0 - X0:x1 - X0].astype(np.float32)
def habiller(out, n):
    lv = TIT.get(n, 0)
    if lv > 0:  # fond sombre arrondi derrière le titre, qui suit son fondu ; les lettres restent dessus
        al = A.titre_opacite * min(1.0, lv / PLATEAU)
        reg = out[by0:by1, bx0:bx1].astype(np.float32); k = (al * BOITE * (1 - LETTRES[n]))[..., None]
        out[by0:by1, bx0:bx1] = (reg * (1 - k) + 12 * k + 0.5).astype(np.uint8)
    s_ = PAR_IMAGE.get(n)
    if s_:  # karaoké : le mot dit en couleur
        t = n / FPS
        for m in s_['mots']:
            if m['t0'] <= t < m['t1']:
                x0, y0, x1, y1 = m['boite']; x0, y0, x1, y1 = max(0, x0 - 3), max(0, y0 - 4), min(W, x1 + 5), min(H, y1 + 6)
                reg = out[y0:y1, x0:x1].astype(np.float32); tt = np.clip((reg @ LUM - 80) / 120, 0, 1)[..., None]
                tt = tt * dans_fond(out, x0, y0, x1, y1)[..., None]   # jamais hors du fond sombre (blouse blanche à côté…)
                out[y0:y1, x0:x1] = (reg * (1 - tt) + reg * COUL / 255 * tt + 0.5).astype(np.uint8)
                break
    return out
def masque_bas(a, b):
    fa = cv2.GaussianBlur(cv2.resize(a, (w, h), interpolation=cv2.INTER_AREA).astype(np.float32), (0, 0), 1.5)
    fb = cv2.GaussianBlur(cv2.resize(b, (w, h), interpolation=cv2.INTER_AREA).astype(np.float32), (0, 0), 1.5)
    d = fb - fa
    pareil = np.abs(d - np.median(d.reshape(-1, 3), 0)).max(-1) < A.seuil
    # ton : la finie (IA faite sur la petite source) n'a pas tout à fait la lumière de la HD ; ajustement b = g*a + o par couleur
    go = []
    for c in range(3):
        x, y = fa[..., c][pareil], fb[..., c][pareil]
        if len(x) > 500 and x.std() > 3:
            g = float(np.clip(np.cov(x, y)[0, 1] / x.var(), 0.8, 1.25)); o = float(y.mean() - g * x.mean())
        else:
            g, o = 1.0, float(np.median(d[..., c]))
        go.append((g, o))
    go = np.array(go, np.float32)
    fa2 = fa * go[:, 0] + go[:, 1]
    m = (np.abs(fb - fa2).max(-1) > A.seuil).astype(np.uint8)
    m = cv2.morphologyEx(m, cv2.MORPH_OPEN, K)          # points isolés (bruit de compression) retirés
    m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, K, iterations=2)
    # garder seulement les vrais ajouts : dans les zones de texte (bande des sous-titres et titres, haut, bas) dès 40 px,
    # ailleurs seulement les grandes zones (écran de téléphone, étiquette, cartes…), remplies en entier (enveloppe convexe).
    # Les petites taches ailleurs sont des écarts entre les deux IA : on garde la HD (sinon taches floues).
    nb_c, lab, st, _ = cv2.connectedComponentsWithStats(m, connectivity=8)
    out = np.zeros_like(m)
    for i in range(1, nb_c):
        x, y, cw, ch, ar = st[i]
        dans_zone = (y + ch > Z_BANDE[0] and y < Z_BANDE[1]) or y < Z_HAUT or y + ch > Z_BAS
        if ar >= A.grand:
            pts = cv2.findNonZero((lab == i).astype(np.uint8)); cv2.fillConvexPoly(out, cv2.convexHull(pts), 1)
        elif dans_zone and ar >= 40:
            # texte : tout le rectangle du texte (les lettres fines de l'ancien texte, plus long, ne sortent pas assez dans la comparaison floue)
            ex, ey = (30, 5) if (y < Z_HAUT or y + ch > Z_BAS) else (2, 2)
            out[max(0, y - ey):y + ch + ey, max(0, x - ex):x + cw + ex] = 1
    return out, go
fen = collections.deque()  # (n, finie, base, masque bas)
stats = []
def sortir(item, voisins):
    n, a, b, _ = item
    go = np.mean(np.stack([v[3][1] for v in voisins]), 0)  # ton lissé sur 5 images
    a = np.clip(a.astype(np.float32) * go[:, 0] + go[:, 1], 0, 255)
    gardee = any(p0 <= n <= p1 for p0, p1 in plans)
    if gardee:
        out = (a + 0.5).astype(np.uint8); part = 1.0
    else:
        m = np.max(np.stack([v[3][0] for v in voisins]), 0)
        M = cv2.resize(m * 255, (W, H), interpolation=cv2.INTER_NEAREST)
        if n in PRES_TITRE: M[by0 - 10:by1 + 10, bx0 - 10:bx1 + 10] = 255
        if A.marge: M = cv2.dilate(M, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * A.marge + 1, 2 * A.marge + 1)))
        al = cv2.GaussianBlur(M.astype(np.float32) / 255, (0, 0), A.plume) if A.plume else M.astype(np.float32) / 255
        out = (a * al[..., None] + b.astype(np.float32) * (1 - al[..., None]) + 0.5).astype(np.uint8)
        part = float(al.mean())
        if A.masques and n % 30 == 0: cv2.imwrite(os.path.join(A.masques, f'm{n:05d}.png'), (al * 255).astype(np.uint8))
    stats.append(part)
    out = habiller(np.ascontiguousarray(out), n)
    wr.stdin.write(out.tobytes())
    if n in apercu and A.dossier_apercu:
        cv2.imwrite(os.path.join(A.dossier_apercu, f'{n:05d}.png'), cv2.cvtColor(np.hstack([item[1], out]), cv2.COLOR_RGB2BGR))
items = {}  # n -> (n, finie, base, masque bas) ; une image sort quand ses 2 voisines suivantes sont lues
def voisins(k): return [items[j] for j in range(k - 2, k + 3) if j in items]
n = A.debut_finie
LV = json.load(open(A.levres_images)) if A.levres_images else []; LVS = set(LV)
RET = {}
for _z in filter(None, A.levres_retour.split(',')):
    _r0, _r1 = map(int, _z.split('-'))
    for _k in range(_r0, _r1 + 1): RET[_k] = (_r1 - _k) / max(1, _r1 - _r0)
    _k = _r1 + 1
    while _k in LVS: RET[_k] = 0.0; _k += 1
lev = lecteur(A.base_levres, sum(1 for k in LV if k < A.debut_finie)) if A.base_levres else None; nlev = 0
for b, a in zip(lecteur(A.base), lecteur(A.finie, A.debut_finie)):
    b_sortie = b
    if lev is not None and n in LVS: b_sortie = next(lev); nlev += 1   # lèvres : même masque (calculé sur la base d'origine), bouche de la base lèvres
    if lev is not None and n in LVS and n in RET:
        poids = RET[n]; b_sortie = b if poids <= 0 else (b_sortie.astype(np.float32) * poids + b.astype(np.float32) * (1 - poids) + 0.5).astype(np.uint8)
    if A.remplacer_finie and os.path.exists(f_ := os.path.join(A.remplacer_finie, f'f{n:05d}.png')):
        a = cv2.cvtColor(cv2.imread(f_), cv2.COLOR_BGR2RGB)
    items[n] = (n, a, b_sortie, masque_bas(a, b))
    k = n - 2
    if k in items:
        sortir(items[k], voisins(k)); items.pop(k - 2, None)
    n += 1
    if nb and n - A.debut_finie >= nb: break
for k in sorted(items):
    if k >= n - 2: sortir(items[k], voisins(k))
wr.stdin.close(); wr.wait()
s = np.array(stats)
print(f'images avec lèvres : {nlev}') if lev is not None else None
print(f'{len(s)} images ; part de la finie gardée : médiane {np.median(s)*100:.1f} %, max {s.max()*100:.1f} % (image {A.debut_finie + int(s.argmax())})')
