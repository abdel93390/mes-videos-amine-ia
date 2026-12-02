"""Passe « étiquette v3 » sur une vidéo 1080 : pour chaque plan, le pot concurrent est repéré sur chaque image (vidéo de suivi 360)
et l'étiquette de l'élève y est posée avec la couleur, l'ombre et la douceur de la scène, les doigts restant devant.
Usage : python3 pots_v3.py config.json suivi360.mp4 entree1080.mp4 sortie.mp4 [--apercu dossier]   (--apercu : seulement début/milieu/fin de chaque plan)
config : {"photo": "...", "tex_quad": [[...]x4], "tex_bas": 1040,
          "plans": [{"images": [a, b], "zone": [x0,y0,x1,y1], "mode": "un"|"plusieurs"|"fixe", "quads": [[[x,y]x4], ...] (fixe)}]}
  un : un seul pot (morceaux de l'étiquette réunis) ; plusieurs : chaque tache rose = un pot ; fixe : coins donnés, posés dans l'ordre (le pot de devant en dernier)."""
import sys, os, json, subprocess
import numpy as np, cv2
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'etiquette'))
import pot3

av = sys.argv[1:]; apercu = None; quads_out = None
if '--quads' in av: i = av.index('--quads'); quads_out = av[i + 1]; del av[i:i + 2]
if '--apercu' in av: i = av.index('--apercu'); apercu = av[i + 1]; del av[i:i + 2]
C = json.load(open(av[0])); SUIVI, ENT, SORT = av[1], av[2], av[3]
tex = cv2.imread(C['photo'])[:, :, ::-1].astype(np.float32); tq = np.array(C['tex_quad'], np.float32); bas = C.get('tex_bas', 1040)
W0, H0 = 360, 640


def lire(v, W, H, a=None, b=None):
    vf = [] if a is None else ['-vf', f"select='between(n\\,{a}\\,{b})'", '-vsync', '0']
    p = subprocess.Popen(['ffmpeg', '-v', 'error', '-i', v] + vf + ['-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], stdout=subprocess.PIPE)
    while True:
        x = p.stdout.read(W * H * 3)
        if len(x) < W * H * 3: break
        yield np.frombuffer(x, np.uint8).reshape(H, W, 3)


def un_pot(f, zone):
    x0, y0, x1, y1 = zone
    m = pot3.rose_mask(f[y0:y1, x0:x1])
    m = cv2.morphologyEx(m, cv2.MORPH_OPEN, np.ones((5, 5), np.uint8)); m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, np.ones((9, 9), np.uint8))
    n, lab, st, _ = cv2.connectedComponentsWithStats(m)
    if n < 2: return []
    mx = st[1:, cv2.CC_STAT_AREA].max()
    keep = [j for j in range(1, n) if st[j, cv2.CC_STAT_AREA] >= max(40, 0.15 * mx)]
    nz = cv2.findNonZero(np.isin(lab, keep).astype(np.uint8))
    if nz is None: return []
    pts = nz + np.array([x0, y0])
    box = cv2.boxPoints(cv2.minAreaRect(pts.astype(np.float32)))
    box = box[np.argsort(box[:, 1])]; h_ = box[:2][np.argsort(box[:2, 0])]; b_ = box[2:][np.argsort(box[2:, 0])]
    return [np.array([h_[0], h_[1], b_[1], b_[0]], np.float32)]


reg = {}
# 1) coins de chaque pot, image par image, lissés dans le temps (sur la vidéo de suivi, rapide)
par_image = {}
for pl in C['plans']:
    a, b = pl['images']; mode = pl.get('mode', 'un')
    tqp = np.array(pl.get('tex_quad', C['tex_quad']), np.float32); basp = pl.get('tex_bas', bas)
    for k in range(a, b + 1): reg[k] = (tqp, basp)
    if mode == 'cles':  # un pot, coins donnés à quelques images clés, interpolés entre elles
        ks = [k for k, _ in pl['cles']]; Qs = np.array([q for _, q in pl['cles']], np.float32)
        for k in range(a, b + 1):
            q = np.stack([np.interp(k, ks, Qs[:, i, j]) for i in range(4) for j in range(2)]).reshape(4, 2).astype(np.float32)
            par_image[k] = par_image.get(k, []) + [q]
        continue
    if mode == 'fixe':  # coins donnés au début (quads) et, si la caméra bouge, à la fin (quads_fin) : interpolés
        q0 = np.array(pl['quads'], np.float32); q1 = np.array(pl.get('quads_fin', pl['quads']), np.float32)
        for k in range(a, b + 1):
            t = (k - a) / max(1, b - a); par_image[k] = par_image.get(k, []) + list(q0 * (1 - t) + q1 * t)
        continue
    det = [un_pot(f, pl['zone']) if mode == 'un' else pot3.rects_pots(f, pl['zone'], aire_min=pl.get('aire_min', 40)) for f in lire(SUIVI, W0, H0, a, b)]
    if mode == 'un':
        ok = [k for k, d in enumerate(det) if d]
        if not ok: continue
        Q = np.array([det[k][0] for k in ok]); tout = np.arange(len(det))
        Qi = np.stack([np.interp(tout, ok, Q[:, i, j]) for i in range(4) for j in range(2)], 1).reshape(-1, 4, 2)
        Ql = np.array([Qi[max(0, i - 2):i + 3].mean(0) for i in range(len(Qi))], np.float32)
        for k, q in enumerate(Ql): par_image[a + k] = par_image.get(a + k, []) + [q]
    else:
        for k, d in enumerate(det): par_image[a + k] = par_image.get(a + k, []) + list(d)
    print(f"plan {a}-{b} ({mode}) : pots trouvés sur {sum(1 for d in det if d)}/{len(det)} images", flush=True)

if quads_out:  # calcul seul : coins de chaque pot (coordonnées 360), pour reelle.py
    json.dump({str(k): [np.asarray(q).tolist() for q in v] for k, v in par_image.items()}, open(quads_out, 'w')); print('coins écrits', quads_out); sys.exit()
# 1b) netteté : réglée une fois par plan, sur l'image du milieu, pour égaler celle de l'étiquette d'origine
regl = {}
for pl in C['plans']:
    a, b = pl['images']; k = (a + b) // 2
    if not par_image.get(k): continue
    f = next(lire(ENT, 1080, 1920, k, k)).copy(); tqp, basp = reg.get(k, (tq, bas))
    d, ac, cible, v = pot3.calibrer(f, par_image[k][0] * 3, tex, tqp, basp)
    for kk in range(a, b + 1): regl[kk] = dict(douceur=d, accent=ac)
    print(f"plan {a}-{b} : netteté d'origine {cible:.0f}, réglage douceur {d} accent {ac} -> {v:.0f}", flush=True)

# 2) pose en 1080
if apercu:
    os.makedirs(apercu, exist_ok=True)
    for pl in C['plans']:
        a, b = pl['images']
        for k in sorted({a, (a + b) // 2, b}):
            f = next(lire(ENT, 1080, 1920, k, k)).copy(); o = f.copy()
            for q in par_image.get(k, []): f = pot3.poser(f, q * 3, tex, *reg.get(k, (tq, bas)), **regl.get(k, {}))
            x0, y0, x1, y1 = [v * 3 for v in pl['zone']]
            cv2.imwrite(f"{apercu}/p{a}_{k}.jpg", np.hstack([o[y0:y1, x0:x1], f[y0:y1, x0:x1]])[:, :, ::-1])
    sys.exit()
wr = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', '1080x1920', '-r', str(C.get('fps', 30)), '-i', '-',
                       '-c:v', 'libx264', '-crf', '12', '-preset', 'veryfast', '-pix_fmt', 'yuv420p', SORT], stdin=subprocess.PIPE)
for k, f in enumerate(lire(ENT, 1080, 1920)):
    if k in par_image:
        f = f.copy()
        for q in par_image[k]: f = pot3.poser(f, q * 3, tex, *reg.get(k, (tq, bas)), **regl.get(k, {}))
    wr.stdin.write(np.ascontiguousarray(f).tobytes())
wr.stdin.close(); wr.wait(); print('écrit', SORT)
