"""Un sous-titre déjà incrusté passe SUR le produit (le flacon grossit pendant un zoom) : on l'efface et on le réécrit
plus bas, sous le produit, dans un fond sombre arrondi. Ecrit les images corrigées en entier (fNNNNN.png) dans <dossier>,
plus apercu.jpg (avant | après) et mots.json (boîtes des mots, à mettre dans le plan karaoké avec leurs heures).
Les images se donnent ensuite à composer_hd.py / repasser_en_hd.py --remplacer-finie <dossier> (ou à remplacer_images.py).

Usage :
  python3 sous_titre_sous_produit.py finie.mp4 dossier --images 9949-9987 --propre 9988 \
      --zone 300,1288,780,1472 --lignes "si vous n'étiez|plus là." --haut 1400 --fiche fiche.json
  --propre : image voisine SANS sous-titre (même plan). Elle est alignée sur chaque image (ECC affine, de proche en proche,
             zoom de 10 % testé) puis collée dans --zone (x0,y0,x1,y1 = ancien sous-titre + son fond, bords adoucis).
  --haut   : haut du nouveau fond sombre, sous le bas du produit (bas du flacon + son ombre + 10 px) sur TOUTES les images.
  --fiche  : style des sous-titres (rendu.sous_titres de la fiche : police, taille, graisse, ombre…), sinon DM Sans 49,5.
  --opacite 0.8 et fond 12 (comme fond_sombre_fini.py), marges 26 / 16 / 20 px autour des lettres, rayon 28.
  Les lettres sont blanches : le mot dit est mis en couleur par le karaoké (plan.json, boîtes de mots.json).
MYBEET, 02/12/2026 : « si vous n'étiez » écrit en blanc sur le bas du flacon Betalia (331,6-332,9 s), illisible."""
import argparse, subprocess, json, os, sys, numpy as np, cv2
sys.path.insert(0, '/home/user/amine-monteur-video-ia/amine/scripts')
from rendu import texte_ombre, ajuste
from PIL import Image, ImageDraw
P = argparse.ArgumentParser(); P.add_argument('finie'); P.add_argument('dossier')
P.add_argument('--images', required=True); P.add_argument('--propre', type=int, required=True)
P.add_argument('--zone', required=True); P.add_argument('--lignes', required=True); P.add_argument('--haut', type=int, required=True)
P.add_argument('--fiche', default=''); P.add_argument('--opacite', type=float, default=0.8)
A = P.parse_args(); os.makedirs(A.dossier, exist_ok=True)
a_, _, b_ = A.images.partition('-'); NS = list(range(int(a_), int(b_ or a_) + 1))
X0, Y0, X1, Y1 = map(int, A.zone.split(',')); LIGNES = A.lignes.split('|')
pr = subprocess.run(['ffprobe', '-v', 'error', '-select_streams', 'v', '-show_entries', 'stream=width,height', '-of', 'csv=p=0', A.finie], capture_output=True, text=True).stdout.split(',')
W, H = int(pr[0]), int(pr[1])
tous = sorted(set(NS + [A.propre])); s = '+'.join(f'eq(n\\,{n})' for n in tous)
raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', A.finie, '-vf', f"select='{s}'", '-vsync', '0', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], capture_output=True).stdout
F = dict(zip(tous, np.frombuffer(raw, np.uint8).reshape(-1, H, W, 3)))
# 1) effacer : image propre alignée (ECC affine) sur chaque image, en partant de la plus proche d'elle
g = lambda im: cv2.GaussianBlur(cv2.cvtColor(im, cv2.COLOR_RGB2GRAY).astype(np.float32), (0, 0), 1.2)
propre = F[A.propre].astype(np.float32); gp = g(F[A.propre])
masque = np.zeros((H, W), np.uint8)
masque[max(0, Y0 - 700):min(H, Y1 + 10), max(0, X0 - 150):min(W, X1 + 150)] = 1; masque[Y0:Y1, X0:X1] = 0
m = np.zeros((H, W), np.float32); cv2.rectangle(m, (X0 + 14, Y0 + 14), (X1 - 14, Y1 - 14), 1, -1); m = cv2.GaussianBlur(m, (0, 0), 6)[..., None]
anneau = np.zeros((H, W), bool); anneau[max(0, Y0 - 30):Y1 + 30, max(0, X0 - 30):X1 + 30] = True; anneau[Y0:Y1, X0:X1] = False
warp = np.eye(2, 3, dtype=np.float32); crit = (cv2.TERM_CRITERIA_EPS | cv2.TERM_CRITERIA_COUNT, 200, 1e-6)
ordre = sorted(NS, key=lambda n: abs(n - A.propre)); OUT = {}
for n in ordre:
    cc, warp = cv2.findTransformECC(gp, g(F[n]), warp, cv2.MOTION_AFFINE, crit, masque, 5)
    w = cv2.warpAffine(propre, warp, (W, H), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)
    im = F[n].astype(np.float32); gain = np.median(im[anneau], 0) / np.maximum(np.median(w[anneau], 0), 1)
    OUT[n] = im * (1 - m) + w * gain * m
    print(f'{n} : alignement {cc:.4f}, échelle {np.sqrt(abs(np.linalg.det(warp[:, :2]))):.3f}', flush=True)
# 2) nouveau sous-titre sous le produit, dans un fond sombre arrondi
st = {}
if A.fiche: st = json.load(open(A.fiche)).get('rendu', {}).get('sous_titres', {})
ST = dict(taille=st.get('taille', 49.5), graisse=st.get('graisse', 600), couleur=tuple(st.get('couleur', [255, 255, 255])),
          ombre=tuple(st.get('couleur_ombre', [0, 0, 0])), decal=tuple(st.get('decalage', [3, 4.5])), flou=st.get('flou', 3.6),
          trait=st.get('trait', 2), interligne=st.get('interligne', 1.24), largeur=st.get('largeur', 990), police_nom=st.get('police', 'DMSans.ttf'))
def lettres(c):
    a = c.arr; ys, xs = np.where((a[..., 3] > 200) & (a[..., :3].min(-1) > 200))
    return xs.min() + c.x0, ys.min() + c.y0, xs.max() + c.x0, ys.max() + c.y0
c = texte_ombre(W, H, LIGNES, H // 2, **ST); y = H // 2 + (A.haut + 16) - lettres(c)[1]
c = texte_ombre(W, H, LIGNES, y, **ST); bb = lettres(c)
x0, y0, x1, y1 = bb[0] - 26, bb[1] - 16, bb[2] + 26, bb[3] + 20; x0, x1 = min(x0, W - 1 - x1), max(x1, W - 1 - x0)
f, taille = ajuste(max(LIGNES, key=len), ST['largeur'], ST['taille'], ST['graisse'], nom=ST['police_nom'])
lh = int(taille * ST['interligne']); yl0 = y - lh * (len(LIGNES) - 1) / 2; d = ImageDraw.Draw(Image.new('RGB', (W, H))); boites = []
for i, l in enumerate(LIGNES):
    yy = yl0 + i * lh; gauche = W / 2 - f.getlength(l) / 2; mots = l.split(' ')
    for j, mo in enumerate(mots):
        boites.append({'mot': mo, 'boite': [int(v) for v in d.textbbox((gauche + f.getlength(' '.join(mots[:j]) + (' ' if j else '')), yy), mo, font=f, anchor='lm')]})
bw, bh = x1 - x0 + 1, y1 - y0 + 1; k = 3
mk = Image.new('L', (bw * k, bh * k), 0); ImageDraw.Draw(mk).rounded_rectangle([0, 0, bw * k - 1, bh * k - 1], radius=28 * k, fill=255)
mb = np.asarray(mk.resize((bw, bh), Image.LANCZOS), np.float32)[..., None] / 255
prev = []
for n in NS:
    im = OUT[n]; reg = im[y0:y1 + 1, x0:x1 + 1]
    im[y0:y1 + 1, x0:x1 + 1] = reg * (1 - mb) + (reg * (1 - A.opacite) + 12 * A.opacite) * mb; c.pose(im)
    out = np.clip(im + 0.5, 0, 255).astype(np.uint8)
    cv2.imwrite(os.path.join(A.dossier, f'f{n:05d}.png'), cv2.cvtColor(out, cv2.COLOR_RGB2BGR))
    if n in (NS[0], NS[len(NS) // 2], NS[-1]):
        ya, yb = max(0, min(Y0, y0) - 200), min(H, max(Y1, y1) + 60)
        p = np.hstack([F[n][ya:yb], np.full((yb - ya, 8, 3), 255, np.uint8), out[ya:yb]]); cv2.putText(p, str(n), (6, 30), 0, 1, (255, 255, 0), 2)
        prev.append(cv2.resize(p, None, fx=0.5, fy=0.5))
cv2.imwrite(os.path.join(A.dossier, 'apercu.jpg'), cv2.cvtColor(np.vstack(prev), cv2.COLOR_RGB2BGR), [cv2.IMWRITE_JPEG_QUALITY, 88])
json.dump({'fond': [int(x0), int(y0), int(x1), int(y1)], 'mots': boites}, open(os.path.join(A.dossier, 'mots.json'), 'w'), ensure_ascii=False)
print(f'fond {x0},{y0}-{x1},{y1} ; {len(NS)} images ; aperçu : {os.path.join(A.dossier, "apercu.jpg")}')
