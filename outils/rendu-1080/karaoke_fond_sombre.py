"""Sous-titres français karaoké sur FOND SOMBRE arrondi, posés sur une base vidéo déjà prête (1080x1920, sans sous-titres),
à partir d'une simple liste de sous-titres datés en images (par ex. ceux d'une ancienne version livrée) et des mots de la voix
(transcription Groq « verbose_json » avec les mots). Pas besoin du dossier de travail de la méthode (tts/*.json).
Usage :
  python3 karaoke_fond_sombre.py <base.mp4> <cues.json> <mots.json> <sortie.mp4> --audio voix.m4a [--zones zones.json]
     [--debut A --fin B] [--y 1410] [--taille 52] [--couleur 216,27,96] [--autre 255,214,0 --plans-autre a-b,c-d] [--crf 20] [--sans-perte]
  cues.json : [[image_debut, image_fin, "texte"], ...] (images de la vidéo d'origine, cadence de la base).
  mots.json : réponse Groq whisper (response_format=verbose_json, timestamp_granularities[]=word) sur la voix FINALE.
  --zones : {"image": [x0, y0, x1, y1]} en 1080x1920, zone de l'ancien sous-titre effacé à chaque image : le fond sombre la couvre
            (même calcul que rendu_karaoke.py --fond-sombre : union des zones pendant le sous-titre ; un ancien sous-titre resté
            sans sous-titre français prolonge le sous-titre d'avant, 2 s au plus).
  base : une vidéo, ou une liste .txt de morceaux (base IA sans perte non recollée, agrandir_rapide.py --sans-assemblage).
  --debut/--fin : essai sur un passage ; la base commence à l'image --base-debut (0 par défaut).
  --inserer clip.mp4:debut[:a-b,c-d] (répétable) : plans déjà faits (photos du produit, post-it…) posés à la place de la base
            à partir de l'image « debut » ; seulement sur les plages a-b (images de la vidéo) si elles sont données.
  --remplacements r.json : liste comme rendu.remplacements de la fiche ([{"images": [a, b], "depuis": [[x, y]], "mode": "aller_retour"}]),
            prise dans la base déjà retouchée (plans insérés compris).
  --patches p.json [--echelle-patches 3] : patches de la fiche (rect + remplir + lignes, coins arrondis avec « rayon ») tracés comme
            rendu.py ; les coordonnées sont multipliées par l'échelle (fiche en 360x640 -> 3 pour du 1080).
  --positions a-b:y,c-d:y : hauteur des sous-titres sur certains passages (ex. plus bas sur les photos du produit).
Style (choix de l'élève, FB1464 v09 / MB1470 v11) : texte blanc, contour noir franc (4 px), petite ombre nette (2,3), aucun flou ;
mot dit en rose Betalia ; fond noir arrondi à 80 %. Une seule compression (crf 20), son copié depuis --audio.
Écrit aussi <sortie>_cues.json (sous-titres réellement affichés, pour le contrôle). Écrit pour MYBEET 8 min 23 en HD (02/12/2026)."""
import argparse, difflib, json, os, re, subprocess, sys, time, unicodedata
import numpy as np
from PIL import Image, ImageDraw
sys.path.insert(0, '/home/user/amine-monteur-video-ia/amine/scripts')
import rendu  # méthode du formateur, lecture seule : police et coupure des lignes

P = argparse.ArgumentParser()
P.add_argument('base'); P.add_argument('cues'); P.add_argument('mots'); P.add_argument('sortie')
P.add_argument('--audio', default=''); P.add_argument('--zones', default='')
P.add_argument('--debut', type=int, default=0); P.add_argument('--fin', type=int, default=0); P.add_argument('--base-debut', type=int, default=0)
P.add_argument('--y', type=int, default=1410); P.add_argument('--taille', type=int, default=52); P.add_argument('--graisse', type=int, default=600)
P.add_argument('--police', default=None); P.add_argument('--largeur', type=int, default=900); P.add_argument('--max-car-ligne', type=int, default=22)
P.add_argument('--interligne', type=float, default=1.18); P.add_argument('--contour', type=int, default=4)
P.add_argument('--couleur', default='216,27,96'); P.add_argument('--autre', default='255,214,0'); P.add_argument('--plans-autre', default='')
P.add_argument('--opacite', type=float, default=0.8); P.add_argument('--rayon', type=int, default=26); P.add_argument('--marge', default='30,16')
P.add_argument('--prolonge', type=int, default=60, help='images max pour prolonger un sous-titre sur un ancien sous-titre resté seul')
P.add_argument('--inserer', action='append', default=[]); P.add_argument('--remplacements', default='')
P.add_argument('--patches', default=''); P.add_argument('--echelle-patches', type=float, default=1); P.add_argument('--positions', default='')
P.add_argument('--crf', type=int, default=20); P.add_argument('--preset', default='slow'); P.add_argument('--sans-perte', action='store_true')
A = P.parse_args()
KA = tuple(int(v) for v in A.couleur.split(',')); KB = tuple(int(v) for v in A.autre.split(','))
MX, MY = (int(v) for v in A.marge.split(','))

def entree(f):  # une vidéo, ou une liste .txt de morceaux (concat ffmpeg), ex. base IA sans perte non recollée
    return ['-f', 'concat', '-safe', '0', '-i', f] if f.endswith('.txt') else ['-i', f]
pr = json.loads(subprocess.run(['ffprobe', '-v', 'error', '-select_streams', 'v:0', '-count_packets', '-show_entries',
                                'stream=width,height,r_frame_rate,nb_read_packets', '-of', 'json', *entree(A.base)], capture_output=True, text=True).stdout)['streams'][0]
W, H = pr['width'], pr['height']; n_, d_ = map(int, pr['r_frame_rate'].split('/')); FPS = n_ / d_
NB = int(pr['nb_read_packets']); D0 = A.debut; D1 = min(A.fin or (A.base_debut + NB), A.base_debut + NB)

def plages(s):
    return [tuple(int(v) for v in p.split('-')) for p in s.split(',') if p]
AUTRE = plages(A.plans_autre)

# 1. sous-titres, et prolongation sur les anciens sous-titres restés seuls (pour garder le fond)
cues = []
for a, b, t in sorted([[int(a), int(b), t] for a, b, t in json.load(open(A.cues))]):
    if cues and cues[-1][2] == t and a <= cues[-1][1] + 2: cues[-1][1] = max(cues[-1][1], b)  # même texte coupé en deux : un seul sous-titre
    else: cues.append([a, b, t])
Z = {int(k): v for k, v in json.load(open(A.zones)).items()} if A.zones else {}
for i in range(len(cues)):
    a, b, t = cues[i]; nxt = cues[i + 1][0] if i + 1 < len(cues) else 10 ** 9
    trou = [n for n in range(b + 1, min(nxt, b + A.prolonge + 1)) if n in Z]
    if trou: cues[i][1] = min(nxt - 1, trou[-1] + 2)

# 2. moment de chaque mot : alignement des mots des sous-titres sur les mots de la voix
def norm(w):
    w = unicodedata.normalize('NFKD', w.lower().replace('’', "'")); w = ''.join(c for c in w if not unicodedata.combining(c))
    return re.sub(r"[^a-z0-9']", '', w)
mv = [w for w in json.load(open(A.mots)).get('words', [])]
voix = [norm(w['word']) for w in mv]
seq = [(k, j, norm(w)) for k, (a, b, t) in enumerate(cues) for j, w in enumerate(t.split())]
sm = difflib.SequenceMatcher(None, [s[2] for s in seq], voix, autojunk=False)
debut_mot = {}
for blk in sm.get_matching_blocks():
    for u in range(blk.size): debut_mot[seq[blk.a + u][:2]] = mv[blk.b + u]['start']
trouves = 0; T = []  # T[k] = liste des images de début de chaque mot du sous-titre k
for k, (a, b, t) in enumerate(cues):
    ws = t.split(); n = len(ws); st = [None] * n
    for j in range(n):
        s = debut_mot.get((k, j))
        if s is not None and a - 6 <= s * FPS <= b + 3: st[j] = max(a, round(s * FPS)); trouves += 1
    st[0] = a
    # mots non retrouvés : horloge par lettres entre les mots retrouvés voisins
    cum = np.cumsum([0] + [len(w) + 1 for w in ws])
    j = 0
    while j < n:
        if st[j] is not None: j += 1; continue
        g = j - 1; dd = j
        while dd < n and st[dd] is None: dd += 1
        fa = st[g]; fb = st[dd] if dd < n else b; ca = cum[g]; cb = cum[dd] if dd < n else cum[n]
        for q in range(j, dd): st[q] = round(fa + (fb - fa) * (cum[q] - ca) / max(1, cb - ca))
        j = dd
    for q in range(1, n): st[q] = max(st[q], st[q - 1])
    T.append(st)
print(f'{len(cues)} sous-titres, {len(seq)} mots, {trouves} calés sur la voix ({100 * trouves / max(1, len(seq)):.0f} %)', flush=True)

# 3. calques : fond sombre + lignes, le mot actif en couleur
def boite_zone(k):
    a, b, _ = cues[k]; rs = [Z[n] for n in range(a, b + 1) if n in Z]
    if not rs: return None
    return (min(r[0] for r in rs) - 8, min(r[1] for r in rs) - 6, max(r[2] for r in rs) + 8, max(r[3] for r in rs) + 6)
cache = {}
POS = [(tuple(int(v) for v in p.split(':')[0].split('-')), int(p.split(':')[1])) for p in A.positions.split(',') if p]
def hauteur(o):
    return next((y for (a, b), y in POS if a <= o <= b), A.y)
def calque(k, act, autre, yc):
    cle = (k, act, autre, yc)
    if cle in cache: return cache[cle]
    if len(cache) > 300: cache.clear()
    t = cues[k][2]; lignes = rendu.coupe(t, A.max_car_ligne)
    fnt, taille = rendu.ajuste(max(lignes, key=len), A.largeur, A.taille, A.graisse, nom=A.police)
    esp = fnt.getlength(' '); lh = round(taille * A.interligne)
    larg = [sum(fnt.getlength(w) for w in l.split()) + esp * (len(l.split()) - 1) for l in lignes]
    h_txt = lh * len(lignes); y0 = yc - h_txt / 2
    bx = [W / 2 - max(larg) / 2 - MX, y0 - MY + taille * 0.08, W / 2 + max(larg) / 2 + MX, y0 + h_txt + MY - taille * 0.05]
    z = boite_zone(k)
    if z and yc == A.y: bx = [min(bx[0], z[0]), min(bx[1], z[1]), max(bx[2], z[2]), max(bx[3], z[3])]
    bx = [max(0, int(bx[0])), max(0, int(bx[1])), min(W, int(bx[2]) + 1), min(H, int(bx[3]) + 1)]
    im = Image.new('RGBA', (bx[2] - bx[0], bx[3] - bx[1]), (0, 0, 0, 0)); dr = ImageDraw.Draw(im)
    dr.rounded_rectangle([0, 0, im.width - 1, im.height - 1], radius=A.rayon, fill=(0, 0, 0, round(255 * A.opacite)))
    kc = KB if autre else KA; q = 0
    for li, l in enumerate(lignes):
        x = W / 2 - larg[li] / 2 - bx[0]; y = y0 + lh * li + lh / 2 - bx[1]
        for w in l.split():
            col = kc if q == act else (255, 255, 255)
            dr.text((x + 2, y + 3), w, font=fnt, fill=(0, 0, 0, 255), anchor='lm', stroke_width=A.contour, stroke_fill=(0, 0, 0, 255))  # ombre nette
            dr.text((x, y), w, font=fnt, fill=col + (255,), anchor='lm', stroke_width=A.contour, stroke_fill=(0, 0, 0, 255))
            x += fnt.getlength(w) + esp; q += 1
    arr = np.asarray(im, np.float32); res = (bx, arr[..., :3], arr[..., 3:] / 255)
    cache[cle] = res; return res

# 4. plans insérés, remplacements, patches
def probe_n(f):
    q = json.loads(subprocess.run(['ffprobe', '-v', 'error', '-select_streams', 'v:0', '-count_packets', '-show_entries',
                                  'stream=width,height,nb_read_packets', '-of', 'json', f], capture_output=True, text=True).stdout)['streams'][0]
    return int(q['nb_read_packets']), (q['width'], q['height'])
def lecteur(f, depuis=0, nb=None, taille=(0, 0)):
    vf = f"select='gte(n\\,{depuis})'" + ('' if tuple(taille) == (W, H) else f',scale={W}:{H}:flags=lanczos')
    return subprocess.Popen(['ffmpeg', '-v', 'error', '-i', f, '-vf', vf, '-vsync', '0', *(['-frames:v', str(nb)] if nb else []),
                             '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, bufsize=W * H * 3 * 4)
def lire_images(f, idx, taille=(W, H)):
    idx = sorted(set(idx)); out = {}
    if not idx: return out
    vf = "select='" + '+'.join(f'eq(n\\,{i})' for i in idx) + "'" + ('' if tuple(taille) == (W, H) else f',scale={W}:{H}:flags=lanczos')
    r = subprocess.run(['ffmpeg', '-v', 'error', *entree(f), '-vf', vf, '-vsync', '0', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], capture_output=True).stdout
    for u, i in enumerate(idx): out[i] = np.frombuffer(r[u * W * H * 3:(u + 1) * W * H * 3], np.uint8).reshape(H, W, 3)
    return out
CLIPS = []
for spec in A.inserer:
    morceaux_ = spec.split(':'); f = morceaux_[0]; deb = int(morceaux_[1])
    if not os.path.exists(f) and deb >= D1: print(f'plan inséré {f} : absent, hors du passage rendu, ignoré'); continue
    nb, taille = probe_n(f)
    pl = plages(morceaux_[2]) if len(morceaux_) > 2 else [(deb, deb + nb - 1)]
    CLIPS.append({'f': f, 'deb': deb, 'nb': nb, 'taille': taille, 'plages': pl, 'lect': None})
    print(f'plan inséré {os.path.basename(f)} : images {deb}-{deb + nb - 1}, posé sur {pl}', flush=True)
def clip_de(o):
    return next((c for c in CLIPS if c['deb'] <= o < c['deb'] + c['nb'] and any(a <= o <= b for a, b in c['plages'])), None)
CARTE = {}
if A.remplacements:
    import common  # méthode du formateur, lecture seule : même correspondance que rendu.py
    CARTE, _ = common.carte_remplacements({'remplacements': json.load(open(A.remplacements))})
    CARTE = {o: s for o, s in CARTE.items() if D0 <= o < D1}
DONS = {}
if CARTE:
    besoin = sorted(set(CARTE.values()))
    DONS = lire_images(A.base, [n - A.base_debut for n in besoin if not clip_de(n)])
    DONS = {n + A.base_debut: v for n, v in DONS.items()}
    for c in CLIPS:
        ici = [n for n in besoin if clip_de(n) is c]
        for n, v in lire_images(c['f'], [n - c['deb'] for n in ici], c['taille']).items(): DONS[n + c['deb']] = v
    print(f'{len(CARTE)} images remplacées par {len(DONS)} images voisines', flush=True)
PATCHES = []
if A.patches:
    e = A.echelle_patches
    for p in json.load(open(A.patches)):
        q = dict(p); q['rect'] = [round(v * e) for v in p['rect']]
        if 'rayon' in p: q['rayon'] = round(p['rayon'] * e)
        q['lignes'] = [dict(l, **{k: l[k] * e for k in ('x', 'y', 'taille', 'largeur') if k in l}) for l in p.get('lignes', [])]
        for l in q['lignes']: l['taille'] = round(l['taille'])
        if q['images'][1] >= D0 and q['images'][0] < D1: PATCHES.append(q)
    print(f'{len(PATCHES)} patches', flush=True)
cpatch = {}
def pose_patch(img, k, p):
    a = img.astype(np.float32); x0, y0, x1, y1 = p['rect']; rem = p.get('remplir', [0, 0, 0])
    if rem == 'median': rem = list(np.median(a[y0:y0 + 10, x0:x1].reshape(-1, 3), axis=0))
    if p.get('rayon'):
        if ('m', k) not in cpatch:
            mk = Image.new('L', (x1 - x0, y1 - y0), 0); ImageDraw.Draw(mk).rounded_rectangle([0, 0, x1 - x0 - 1, y1 - y0 - 1], radius=p['rayon'], fill=255)
            cpatch[('m', k)] = (np.asarray(mk, np.float32) / 255)[..., None]
        m = cpatch[('m', k)]; a[y0:y1, x0:x1] = a[y0:y1, x0:x1] * (1 - m) + np.array(rem, np.float32) * m
    else: a[y0:y1, x0:x1] = np.array(rem, np.float32)
    if k not in cpatch: cpatch[k] = rendu.patch_calque(W, H, p)
    cpatch[k].pose(a)
    return np.clip(a + 0.5, 0, 255).astype(np.uint8)

# 5. rendu image par image, une seule compression
ia = subprocess.Popen(['ffmpeg', '-v', 'error', *entree(A.base), '-vf', f"select='gte(n\\,{D0 - A.base_debut})'", '-vsync', '0',
                       '-frames:v', str(D1 - D0), '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], stdout=subprocess.PIPE, bufsize=W * H * 3 * 4)
enc = (['-c:v', 'libx264', '-qp', '0', '-preset', 'ultrafast', '-pix_fmt', 'yuv444p'] if A.sans_perte else
       ['-c:v', 'libx264', '-crf', str(A.crf), '-preset', A.preset, '-profile:v', 'high', '-pix_fmt', 'yuv420p'])
aud = (['-ss', f'{D0 / FPS:.4f}', '-t', f'{(D1 - D0) / FPS:.4f}', '-i', A.audio] if A.audio else [])
wr = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', f'{n_}/{d_}', '-i', '-', *aud,
                       '-map', '0:v', *(['-map', '1:a', '-c:a', 'aac', '-b:a', '192k'] if A.audio else []), *enc, '-movflags', '+faststart', A.sortie],
                      stdin=subprocess.PIPE)
ki = 0; t0 = time.time(); affiches = []
for o in range(D0, D1):
    raw = ia.stdout.read(W * H * 3)
    if len(raw) < W * H * 3: print('base plus courte que prévu, arrêt à l’image', o); break
    img = np.frombuffer(raw, np.uint8).reshape(H, W, 3)
    c = clip_de(o)
    for c2 in CLIPS:  # chaque plan inséré est lu dans l'ordre, image par image, pendant toute sa durée
        if c2['deb'] <= o < c2['deb'] + c2['nb']:
            if c2['lect'] is None: c2['lect'] = lecteur(c2['f'], o - c2['deb'], c2['deb'] + c2['nb'] - o, c2['taille'])
            r2 = c2['lect'].stdout.read(W * H * 3)
            if c2 is c and len(r2) == W * H * 3: img = np.frombuffer(r2, np.uint8).reshape(H, W, 3)
    if o in CARTE: img = DONS[CARTE[o]]
    for k, p in enumerate(PATCHES):
        if p['images'][0] <= o <= p['images'][1]: img = pose_patch(img, k, p)
    while ki < len(cues) and cues[ki][1] < o: ki += 1
    if ki < len(cues) and cues[ki][0] <= o <= cues[ki][1]:
        st = T[ki]; act = max(j for j in range(len(st)) if st[j] <= o)
        bx, rgb, al = calque(ki, act, any(a <= o <= b for a, b in AUTRE), hauteur(o))
        img = img.copy(); zone = img[bx[1]:bx[3], bx[0]:bx[2]].astype(np.float32)
        img[bx[1]:bx[3], bx[0]:bx[2]] = np.clip(zone * (1 - al) + rgb * al + 0.5, 0, 255).astype(np.uint8)
        if not affiches or affiches[-1][2] != cues[ki][2] or affiches[-1][1] != o - 1: affiches.append([o, o, cues[ki][2]])
        else: affiches[-1][1] = o
    wr.stdin.write(img.tobytes())
    if (o - D0) % 1500 == 1499: print(f'  {o - D0 + 1}/{D1 - D0} images, {time.time() - t0:.0f} s', flush=True)
wr.stdin.close(); wr.wait(); ia.stdout.close(); ia.wait()
json.dump(affiches, open(os.path.splitext(A.sortie)[0] + '_cues.json', 'w'), ensure_ascii=False)
print(f'fini -> {A.sortie} : images {D0}-{D1 - 1}, {len(affiches)} sous-titres affichés, {time.time() - t0:.0f} s')
