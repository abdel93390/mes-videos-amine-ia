"""Étiquette « réelle » pour un pot qui bouge et penche (pot tenu en main) : on GARDE l'étiquette du concurrent, on efface seulement
ses informations (marque, titres, mentions, icônes) et on écrit celles de l'élève au même endroit, puis on pose ces seules zones sur
chaque image, avec la lumière, la couleur et la netteté de l'image. Le reste du pot (forme, reflets, ronds décoratifs, doigts) reste l'original.
Différence avec outils/photos-produit/etiquette-reelle (pot droit, cylindre déroulé) : ici l'étiquette est « redressée » avec le
quadrilatère du pot suivi image par image (pots_v3.py), qui suit aussi l'inclinaison.
Étapes :
  python3 reelle.py fabriquer plan.json          -> etiquette_neuve.png, zones.png, apercu (à partir de l'image de référence redressée)
  python3 reelle.py poser plan.json pots.json suivi360.mp4 entree1080.mp4 sortie.mp4 [--apercu dossier]
plan.json : {"ref": "rect_1903.png" (étiquette redressée), "quad_ref": [[x,y]x4] (coins du rose sur l'image de référence, 1080),
             "etendre_bas": 0.10, "effacer": [{"boite":[x0,y0,x1,y1], "remplir":"rose"|"blanc"}],
             "elements": [{"type":"texte","texte":"EXTRAIT","boite":[x0,y0,x1,y1],"couleur":"blanc_txt"|[r,g,b]} |
                          {"type":"rect","boite":[...],"rayon":r,"couleur":...} | {"type":"cercle","centre":[x,y],"rayon":r,"couleur":...} |
                          {"type":"icone","image":"feuille.png","boite":[...],"couleur":...}],
             "couleurs": {"blanc_txt": {"boite":[...],"quoi":"clair"}, ...}}"""
import sys, os, json, subprocess
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont
ICI = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, ICI)
import pot3
POLICE = '/home/user/mes-videos-amine-ia/outils/polices/Poppins-Bold.ttf'
if not os.path.exists(POLICE): POLICE = '/tmp/claude-0/-home-user/df0c0a87-8c6c-5d73-959b-ccfd7f62e1df/scratchpad/main_wt/outils/polices/Poppins-Bold.ttf'


def masque_texte(txt, w, h, ech=4):
    f = ImageFont.truetype(POLICE, int(h * ech * 1.4)); l, t, r, b = f.getbbox(txt)
    im = Image.new('L', (r - l + 40, b - t + 40), 0); ImageDraw.Draw(im).text((20 - l, 20 - t), txt, font=f, fill=255)
    a = np.asarray(im); ys, xs = np.where(a > 127); a = a[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
    return np.asarray(Image.fromarray(a).resize((w, h), Image.LANCZOS)).astype(np.float32) / 255


def largeur_texte(txt, h):
    f = ImageFont.truetype(POLICE, 400); l, t, r, b = f.getbbox(txt)
    a = Image.new('L', (r - l + 40, b - t + 40), 0); ImageDraw.Draw(a).text((20 - l, 20 - t), txt, font=f, fill=255)
    a = np.asarray(a); ys, xs = np.where(a > 127); return int(round((xs.max() - xs.min() + 1) / (ys.max() - ys.min() + 1) * h))


def couleur(R, boite, quoi):
    x0, y0, x1, y1 = boite; z = R[y0:y1, x0:x1].reshape(-1, 3).astype(int); m = z.min(1)
    sel = z[m >= max(150, np.percentile(m, 90) - 15)] if quoi == 'clair' else z[(m < 150) & (z.max(1) > z.min(1) + 60)]
    return [int(v) for v in np.median(sel, 0)]


def remplir(R, boite, quoi):
    """efface une boîte : fond lisse (rose ou blanc) reconstruit à partir des pixels de ce fond autour, lumière gardée"""
    x0, y0, x1, y1 = boite; Rf = R.astype(np.float32); H, W = R.shape[:2]
    if quoi == 'rose': fond = pot3.rose_mask(R).astype(np.uint8)
    else: fond = ((R.min(-1) > 170) & ((R.max(-1).astype(int) - R.min(-1)) < 30)).astype(np.uint8)
    fond = cv2.erode(fond, np.ones((7, 7), np.uint8))
    m = np.zeros((H, W), np.uint8); m[y0:y1, x0:x1] = 1
    fond = fond * (1 - cv2.dilate(m, np.ones((3, 3), np.uint8)))  # dans la boîte, rien n'est sûr
    s = 0.06 * W; out = Rf.copy(); den = cv2.GaussianBlur(fond.astype(np.float32), (0, 0), s)
    for c in range(3): out[..., c] = cv2.GaussianBlur(Rf[..., c] * fond, (0, 0), s) / np.maximum(den, 1e-4)
    bruit = (Rf - cv2.GaussianBlur(Rf, (0, 0), 2)); grain = np.random.default_rng(1).normal(0, 1, (H, W, 1)) * float(np.std(bruit[fond > 0]) * 0.8)
    out = out + grain
    mm = cv2.GaussianBlur(m.astype(np.float32), (0, 0), 2)[..., None]
    return np.clip(Rf * (1 - mm) + out * mm, 0, 255), m


def lama(R, M, modele=os.path.expanduser('~/.cache/effaceur/big-lama.pt')):
    import torch
    m = torch.jit.load(modele, map_location='cpu').eval(); H, W = M.shape
    hp, wp = (H + 7) // 8 * 8, (W + 7) // 8 * 8
    x = np.pad(R, ((0, hp - H), (0, wp - W), (0, 0)), mode='symmetric'); mm = np.pad(M, ((0, hp - H), (0, wp - W)))
    with torch.inference_mode():
        y = m(torch.from_numpy(x).permute(2, 0, 1)[None].float() / 255, torch.from_numpy(mm).float()[None, None])
    y = (y.clamp(0, 1) * 255).byte()[0].permute(1, 2, 0).numpy()[:H, :W]
    a = cv2.GaussianBlur(M.astype(np.float32), (0, 0), 1.5)[..., None]
    return (R * (1 - a) + y * a).astype(np.uint8)


def fabriquer(P):
    R = cv2.imread(P['ref'])[:, :, ::-1].copy(); H, W = R.shape[:2]
    cols = {k: (couleur(R, v['boite'], v['quoi']) if isinstance(v, dict) else v) for k, v in P.get('couleurs', {}).items()}
    col = lambda c: np.array(cols[c] if isinstance(c, str) else c, np.float32)
    # effacer : seulement les lettres/dessins du concurrent (masque serré), refaits par LaMa ; le vrai fond autour reste
    Ri = R.astype(np.int16); M = np.zeros((H, W), np.uint8)
    for e in P['effacer']:
        x0, y0, x1, y1 = e['boite']
        if e.get('serre'):  # lettres seulement (fond détaillé autour)
            z = Ri[y0:y1, x0:x1]
            lettres = ((~pot3.rose_mask(R[y0:y1, x0:x1]).astype(bool)) & (z.mean(-1) > 110)) if e['remplir'] == 'rose' else ((z.min(-1) < 175) | ((z.max(-1) - z.min(-1)) > 40))
            M[y0:y1, x0:x1] |= lettres.astype(np.uint8)
        else:  # boîte entière (fond uni : LaMa refait le dégradé de lumière ; les ombres des lettres partent aussi)
            M[y0:y1, x0:x1] = 1
    M = cv2.dilate(M, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (P.get('marge_lettres', 9),) * 2))
    N = lama(R, M).astype(np.float32); Z = M.astype(np.float32); D = np.zeros((H, W), np.float32)
    for e in P['elements']:
        if e['type'] == 'texte':
            x0, y0, x1, y1 = e['boite']
            if x1 - x0 <= 0 or e.get('largeur_auto'):  # largeur selon la police, centrée sur x0 (= centre)
                w = largeur_texte(e['texte'], y1 - y0); xc = e['boite'][0] if e.get('largeur_auto') else x0; x0, x1 = int(xc - w / 2), int(xc - w / 2) + w
            a = masque_texte(e['texte'], x1 - x0, y1 - y0)
            if e.get('graisse'): k = max(1, int(abs(e['graisse']))); a = (cv2.erode if e['graisse'] < 0 else cv2.dilate)(a, np.ones((k, k), np.uint8))
            al = np.zeros((H, W), np.float32); al[y0:y1, x0:x1] = a
        elif e['type'] == 'rect':
            x0, y0, x1, y1 = e['boite']; im = Image.new('L', (W * 4, H * 4), 0)
            ImageDraw.Draw(im).rounded_rectangle([x0 * 4, y0 * 4, x1 * 4, y1 * 4], radius=e.get('rayon', 0) * 4, fill=255)
            al = np.asarray(im.resize((W, H), Image.LANCZOS)).astype(np.float32) / 255
        elif e['type'] == 'cercle':
            (cx, cy), r = e['centre'], e['rayon']; im = Image.new('L', (W * 4, H * 4), 0)
            ImageDraw.Draw(im).ellipse([(cx - r) * 4, (cy - r) * 4, (cx + r) * 4, (cy + r) * 4], fill=255)
            al = np.asarray(im.resize((W, H), Image.LANCZOS)).astype(np.float32) / 255
        elif e['type'] == 'icone':
            x0, y0, x1, y1 = e['boite']; ic = cv2.imread(e['image'], cv2.IMREAD_GRAYSCALE).astype(np.float32) / 255
            al = np.zeros((H, W), np.float32); al[y0:y1, x0:x1] = cv2.resize(ic, (x1 - x0, y1 - y0), interpolation=cv2.INTER_AREA)
        N = N * (1 - al[..., None]) + col(e['couleur']) * al[..., None]
        Z = np.maximum(Z, cv2.dilate((al > 0.02).astype(np.float32), np.ones((9, 9), np.uint8))); D = np.maximum(D, al)
    # lumière : les éléments neufs prennent la lumière lente de l'étiquette d'origine (ombre du pot)
    L0 = cv2.GaussianBlur(R.astype(np.float32).mean(-1), (0, 0), 0.08 * W); L0 = L0 / np.median(L0)
    N = np.where(D[..., None] > 0, N * np.clip(L0, 0.6, 1.2)[..., None] ** 0.6, N)
    N = cv2.GaussianBlur(np.clip(N, 0, 255), (0, 0), P.get('douceur', 0.6))  # bords comme une vraie impression filmée
    Zf = cv2.GaussianBlur(cv2.dilate(Z, np.ones((5, 5), np.uint8)), (0, 0), 2.5)
    base = os.path.splitext(P['ref'])[0]
    cv2.imwrite(base + '_neuve.png', np.clip(N, 0, 255).astype(np.uint8)[:, :, ::-1]); cv2.imwrite(base + '_zones.png', (Zf * 255).astype(np.uint8))
    ap = np.hstack([R, np.clip(N, 0, 255).astype(np.uint8)]); cv2.imwrite(base + '_avant_apres.jpg', cv2.resize(ap, None, fx=0.5, fy=0.5)[:, :, ::-1])
    print('écrit', base + '_neuve.png', base + '_zones.png', '| couleurs', cols)


_SIFT = {}
def caler(f, Hq, O, Z, ech=0.5):
    """rect -> image par points SIFT : les lettres et dessins de l'étiquette du concurrent (référence) retrouvés dans l'image"""
    sift = _SIFT.setdefault('s', cv2.SIFT_create(4000))
    if 'ref' not in _SIFT:
        g = cv2.cvtColor(O.astype(np.uint8), cv2.COLOR_RGB2GRAY); h, w = g.shape
        oi = O.astype(np.int16); dg = (oi[..., 1] - oi[..., 2] > 6) & (oi[..., 0] - oi[..., 2] > 14)
        m = np.zeros((h, w), np.uint8); m[int(0.08 * h):int(0.95 * h), int(0.08 * w):int(0.95 * w)] = 255
        m[cv2.dilate(dg.astype(np.uint8), np.ones((15, 15), np.uint8)) > 0] = 0
        _SIFT['ref'] = sift.detectAndCompute(g, m)
    kr, dr = _SIFT['ref']
    q = cv2.perspectiveTransform(np.float32([[0, 0], [O.shape[1], 0], [O.shape[1], O.shape[0]], [0, O.shape[0]]])[None], Hq)[0]
    x0, y0 = np.maximum(0, q.min(0) - 200).astype(int); x1, y1 = np.minimum([f.shape[1], f.shape[0]], q.max(0) + 250).astype(int)
    g = cv2.cvtColor(np.ascontiguousarray(f[y0:y1, x0:x1]), cv2.COLOR_RGB2GRAY)
    k2, d2 = sift.detectAndCompute(g, None)
    if d2 is None or len(k2) < 10: return Hq, 0.0
    bf = cv2.BFMatcher(); bons = []
    for mm in bf.knnMatch(dr, d2, k=2):
        if len(mm) == 2 and mm[0].distance < 0.8 * mm[1].distance: bons.append(mm[0])
    if len(bons) < 12: return Hq, 0.0
    A = np.float32([kr[m.queryIdx].pt for m in bons]); B = np.float32([k2[m.trainIdx].pt for m in bons]) + [x0, y0]
    Hk, inl = cv2.findHomography(A, B, cv2.RANSAC, 5.0)
    if Hk is None or inl.sum() < 12: return Hq, 0.0
    # garde-fou : pas plus de 25 % d'écart de taille ni de 15 % de déplacement par rapport au rose
    qk = cv2.perspectiveTransform(np.float32([[0, 0], [O.shape[1], 0], [O.shape[1], O.shape[0]], [0, O.shape[0]]])[None], Hk)[0]
    l0 = np.linalg.norm(q[1] - q[0]); l1 = np.linalg.norm(qk[1] - qk[0])
    if not (0.6 < l1 / l0 < 1.7) or np.linalg.norm(qk.mean(0) - q.mean(0)) > 0.45 * l0: return Hq, 0.0
    return Hk, float(inl.sum()) / 100.0


def etendre(q, e):
    q = np.array(q, np.float32).copy(); q[3] = q[0] + (q[3] - q[0]) * (1 + e); q[2] = q[1] + (q[2] - q[1]) * (1 + e); return q


def poser(P, POTS, SUIVI, ENT, SORT, apercu=None):
    base = os.path.splitext(P['ref'])[0]
    N = cv2.imread(base + '_neuve.png')[:, :, ::-1].astype(np.float32); O = cv2.imread(P['ref'])[:, :, ::-1].astype(np.float32)
    Z = cv2.imread(base + '_zones.png', cv2.IMREAD_GRAYSCALE).astype(np.float32) / 255; h, w = Z.shape
    rect = np.float32([[0, 0], [w, 0], [w, h], [0, h]]); e = P.get('etendre_bas', 0.10)
    # quads de chaque image : même calcul que pots_v3.py (lancé en mode « calcul seul »)
    if not os.path.exists(base + '_quads.json'):
        subprocess.run([sys.executable, os.path.join(ICI, 'pots_v3.py'), POTS, SUIVI, ENT, '/dev/null', '--quads', base + '_quads.json'], check=True)
    Q = {int(k): [np.array(x, np.float32) for x in v] for k, v in json.load(open(base + '_quads.json')).items()}
    sel = set(int(x) for x in P.get('images_seules', [])) if P.get('images_seules') else None
    W_, H_ = 1080, 1920
    # passe 1 : calage précis de chaque pot sur l'étiquette de référence
    Hs = {}; scores = []; bon = {}
    lec = subprocess.Popen(['ffmpeg', '-v', 'error', '-i', ENT, '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], stdout=subprocess.PIPE); k = 0
    while True:
        buf = lec.stdout.read(W_ * H_ * 3)
        if len(buf) < W_ * H_ * 3: break
        if k in Q and (sel is None or k in sel or any(abs(k - s) <= 3 for s in sel)):
            f = np.frombuffer(buf, np.uint8).reshape(H_, W_, 3); Hs[k] = []
            for q in Q[k]:
                Hq = cv2.getPerspectiveTransform(rect, etendre(q * 3, e)); Hk, cc = caler(f, Hq, O, Z)
                ok = cc > P.get('ecc_min', 0.6); Hs[k].append(Hk if ok else Hq); scores.append(cc)
                if len(Q[k]) == 1: bon[k] = ok
        k += 1
    print(f"calage : {len(scores)} pots, corrélation médiane {np.median(scores):.2f}, {sum(1 for c in scores if c <= P.get('ecc_min', 0.6))} sous le seuil", flush=True)
    # passe 2 : images où le suivi a échoué -> coins interpolés entre les bonnes voisines ; puis lissage (un pot par image seulement)
    C = {k: cv2.perspectiveTransform(rect[None], v[0])[0] for k, v in Hs.items() if len(v) == 1 and bon.get(k)}
    for k, v in Hs.items():
        if len(v) != 1 or bon.get(k): continue
        av = [j for j in range(k - 1, k - 13, -1) if j in C]; ap = [j for j in range(k + 1, k + 13) if j in C]
        if av and ap: a_, b_ = av[0], ap[0]; t = (k - a_) / (b_ - a_); C[k] = C[a_] * (1 - t) + C[b_] * t
        elif av or ap: C[k] = C[(av or ap)[0]]
    for k in list(Hs):
        if len(Hs[k]) == 1 and k not in C: C[k] = cv2.perspectiveTransform(rect[None], Hs[k][0])[0]
    for k in list(C):
        voisins = [C[j] for j in range(k - 2, k + 3) if j in C]
        Hs[k] = [cv2.getPerspectiveTransform(rect, np.mean(voisins, 0).astype(np.float32))]
    lec = subprocess.Popen(['ffmpeg', '-v', 'error', '-i', ENT, '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], stdout=subprocess.PIPE)
    wr = None if apercu else subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W_}x{H_}', '-r', '30', '-i', '-',
                                                '-c:v', 'libx264', '-crf', '12', '-preset', 'veryfast', '-pix_fmt', 'yuv420p', SORT], stdin=subprocess.PIPE)
    if apercu: os.makedirs(apercu, exist_ok=True)
    k = 0
    while True:
        buf = lec.stdout.read(W_ * H_ * 3)
        if len(buf) < W_ * H_ * 3: break
        f = np.frombuffer(buf, np.uint8).reshape(H_, W_, 3).copy()
        if k in Q and (sel is None or k in sel):
            o = f.copy()
            for j, q in enumerate(Q[k]): f = une(f, etendre(q * 3, e), N, O, Z, rect, Hs.get(k, [None] * 9)[j] if k in Hs and j < len(Hs[k]) else None)
            if apercu: cv2.imwrite(f'{apercu}/k{k}.jpg', np.hstack([o, f])[:, :, ::-1])
        if wr: wr.stdin.write(f.tobytes())
        k += 1
    if wr: wr.stdin.close(); wr.wait(); print('écrit', SORT)


def une(f, q, N, O, Z, rect, Hm=None):
    H_, W_ = f.shape[:2]
    if Hm is None: Hm = cv2.getPerspectiveTransform(rect, q)
    else: q = cv2.perspectiveTransform(rect[None], Hm)[0]
    x0, y0 = np.floor(q.min(0)).astype(int) - 20; x1, y1 = np.ceil(q.max(0)).astype(int) + 20
    x0, y0 = max(0, x0), max(0, y0); x1, y1 = min(W_, x1), min(H_, y1)
    if x1 - x0 < 8 or y1 - y0 < 8: return f
    T = np.array([[1, 0, -x0], [0, 1, -y0], [0, 0, 1]], np.float64) @ Hm; sz = (x1 - x0, y1 - y0)
    Nw = cv2.warpPerspective(N, T, sz, flags=cv2.INTER_AREA); Ow = cv2.warpPerspective(O, T, sz, flags=cv2.INTER_AREA)
    Zw = cv2.warpPerspective(Z, T, sz, flags=cv2.INTER_LINEAR); Iw = cv2.warpPerspective(np.ones(Z.shape, np.float32), T, sz)
    c = f[y0:y1, x0:x1].astype(np.float32); ci = c.astype(np.int16)
    # doigts (os beige, vert > bleu), ouverts pour ne pas prendre les lettres jaunies
    R_, G_, B_ = ci[..., 0], ci[..., 1], ci[..., 2]
    larg = np.linalg.norm(q[1] - q[0])
    dg = ((G_ - B_ > 6) & (R_ - B_ > 14) & (R_ > 60)).astype(np.uint8)
    kf = max(3, int(0.02 * larg)) | 1; dg = cv2.morphologyEx(dg, cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (kf, kf)))
    dg = cv2.dilate(dg, np.ones((3, 3), np.uint8)).astype(np.float32)
    # lumière et couleur : rapport image / référence sur le fond (rose et blanc) autour, très lisse
    fond = ((pot3.rose_mask(c.astype(np.uint8)) > 0) | ((ci.min(-1) > 150) & ((ci.max(-1) - ci.min(-1)) < 35))) & (Iw > 0.99) & (dg == 0)
    fond = fond & (Zw < 0.05)  # hors des zones (là, l'image a encore les lettres du concurrent)
    s = max(4, 0.1 * larg); fm = fond.astype(np.float32); den = cv2.GaussianBlur(fm, (0, 0), s)
    gain = np.ones_like(c)
    if fm.sum() > 50:
        for ch in range(3):
            a = cv2.GaussianBlur(c[..., ch] * fm, (0, 0), s) / np.maximum(den, 1e-4); b = cv2.GaussianBlur(Ow[..., ch] * fm, (0, 0), s) / np.maximum(den, 1e-4)
            g = np.clip(a / np.maximum(b, 1), 0.5, 1.8); med = np.median(g[fm > 0]); gain[..., ch] = np.where(den > 0.02, g, med)
    new = np.clip(Nw * gain, 0, 255)
    # netteté : flou choisi pour que la référence posée ait la netteté de l'image (mesurée hors zones)
    m = (Iw > 0.99) & (Zw < 0.05)
    if m.sum() > 200:
        lap = lambda a: cv2.Laplacian(cv2.cvtColor(np.clip(a, 0, 255).astype(np.uint8), cv2.COLOR_RGB2GRAY).astype(np.float32), cv2.CV_32F)[m].var()
        cible = lap(c); best = (1e9, 0)
        for sg in (0, 0.5, 0.8, 1.1, 1.5, 2.0, 2.8):
            v = lap(cv2.GaussianBlur(Ow * gain, (0, 0), sg) if sg else Ow * gain); d = abs(np.log(max(v, 1) / max(cible, 1)))
            if d < best[0]: best = (d, sg)
        if best[1]: new = cv2.GaussianBlur(new, (0, 0), best[1])
    al = (Zw * Iw * (1 - cv2.GaussianBlur(dg, (0, 0), 0.8)))[..., None]
    f[y0:y1, x0:x1] = np.clip(c * (1 - al) + new * al, 0, 255).astype(np.uint8)
    return f


if __name__ == '__main__':
    a = sys.argv[1:]
    if a[0] == 'fabriquer': fabriquer(json.load(open(a[1])))
    else:
        ap = None
        if '--apercu' in a: i = a.index('--apercu'); ap = a[i + 1]; del a[i:i + 2]
        poser(json.load(open(a[1])), a[2], a[3], a[4], a[5], ap)
