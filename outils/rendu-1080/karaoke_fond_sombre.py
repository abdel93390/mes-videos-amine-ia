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
  --debut/--fin : essai sur un passage ; la base commence à l'image --base-debut (0 par défaut).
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
P.add_argument('--crf', type=int, default=20); P.add_argument('--preset', default='slow'); P.add_argument('--sans-perte', action='store_true')
A = P.parse_args()
KA = tuple(int(v) for v in A.couleur.split(',')); KB = tuple(int(v) for v in A.autre.split(','))
MX, MY = (int(v) for v in A.marge.split(','))

pr = json.loads(subprocess.run(['ffprobe', '-v', 'error', '-select_streams', 'v:0', '-count_packets', '-show_entries',
                                'stream=width,height,r_frame_rate,nb_read_packets', '-of', 'json', A.base], capture_output=True, text=True).stdout)['streams'][0]
W, H = pr['width'], pr['height']; n_, d_ = map(int, pr['r_frame_rate'].split('/')); FPS = n_ / d_
NB = int(pr['nb_read_packets']); D0 = A.debut; D1 = min(A.fin or (A.base_debut + NB), A.base_debut + NB)

def plages(s):
    return [tuple(int(v) for v in p.split('-')) for p in s.split(',') if p]
AUTRE = plages(A.plans_autre)

# 1. sous-titres, et prolongation sur les anciens sous-titres restés seuls (pour garder le fond)
cues = sorted([[int(a), int(b), t] for a, b, t in json.load(open(A.cues))])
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
def calque(k, act, autre):
    cle = (k, act, autre)
    if cle in cache: return cache[cle]
    if len(cache) > 300: cache.clear()
    t = cues[k][2]; lignes = rendu.coupe(t, A.max_car_ligne)
    fnt, taille = rendu.ajuste(max(lignes, key=len), A.largeur, A.taille, A.graisse, nom=A.police)
    esp = fnt.getlength(' '); lh = round(taille * A.interligne)
    larg = [sum(fnt.getlength(w) for w in l.split()) + esp * (len(l.split()) - 1) for l in lignes]
    h_txt = lh * len(lignes); y0 = A.y - h_txt / 2
    bx = [W / 2 - max(larg) / 2 - MX, y0 - MY + taille * 0.08, W / 2 + max(larg) / 2 + MX, y0 + h_txt + MY - taille * 0.05]
    z = boite_zone(k)
    if z: bx = [min(bx[0], z[0]), min(bx[1], z[1]), max(bx[2], z[2]), max(bx[3], z[3])]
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

# 4. rendu image par image, une seule compression
ia = subprocess.Popen(['ffmpeg', '-v', 'error', '-i', A.base, '-vf', f"select='gte(n\\,{D0 - A.base_debut})'", '-vsync', '0',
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
    while ki < len(cues) and cues[ki][1] < o: ki += 1
    if ki < len(cues) and cues[ki][0] <= o <= cues[ki][1]:
        st = T[ki]; act = max(j for j in range(len(st)) if st[j] <= o)
        bx, rgb, al = calque(ki, act, any(a <= o <= b for a, b in AUTRE))
        img = img.copy(); zone = img[bx[1]:bx[3], bx[0]:bx[2]].astype(np.float32)
        img[bx[1]:bx[3], bx[0]:bx[2]] = np.clip(zone * (1 - al) + rgb * al + 0.5, 0, 255).astype(np.uint8)
        if not affiches or affiches[-1][2] != cues[ki][2] or affiches[-1][1] != o - 1: affiches.append([o, o, cues[ki][2]])
        else: affiches[-1][1] = o
    wr.stdin.write(img.tobytes())
    if (o - D0) % 1500 == 1499: print(f'  {o - D0 + 1}/{D1 - D0} images, {time.time() - t0:.0f} s', flush=True)
wr.stdin.close(); wr.wait(); ia.stdout.close(); ia.wait()
json.dump(affiches, open(os.path.splitext(A.sortie)[0] + '_cues.json', 'w'), ensure_ascii=False)
print(f'fini -> {A.sortie} : images {D0}-{D1 - 1}, {len(affiches)} sous-titres affichés, {time.time() - t0:.0f} s')
