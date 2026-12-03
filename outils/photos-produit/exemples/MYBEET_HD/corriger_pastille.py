"""Réécrit à la main un petit texte mal recopié par l'IA dans une pastille blanche arrondie de l'étiquette (ex. « Compléentalimertaire »
sur kie_12155, MYBEET 6:44). Gratuit ; ne jamais redemander à l'IA de corriger un mot sur sa propre image.
Usage : python3 corriger_pastille.py <image_brute.png> <sortie.png> <xA> <yA> <xB> <yB> <largeur> "<texte>" [couleur B,G,R]
- A et B : milieux des deux bouts arrondis de la pastille (à mesurer sur l'image, profil de saturation le long de l'axe :
  la pastille est peu saturée même dans l'ombre, alors que sa partie ombrée n'est plus « blanche »).
- Le fond de la pastille est refait à partir de ses seuls pixels peu saturés (flou normalisé : l'ombrage est gardé), puis le texte
  est écrit en Poppins Bold, resserré pour occuper 82 % de la longueur, lu de bas en haut (de A vers… le bout le plus haut)."""
import sys, cv2, numpy as np
from PIL import Image, ImageDraw, ImageFont
src, out = sys.argv[1], sys.argv[2]; xa, ya, xb, yb, larg = map(float, sys.argv[3:8]); T = sys.argv[8]
tc = np.array([float(v) for v in sys.argv[9].split(',')]) if len(sys.argv) > 9 else np.array([68., 40., 145.])
k = cv2.imread(src).astype(np.float32); hsv = cv2.cvtColor(k.astype(np.uint8), cv2.COLOR_BGR2HSV); H, W = k.shape[:2]
A, B = np.array([xa, ya]), np.array([xb, yb]); L = np.linalg.norm(B - A); d = (B - A) / L; nrm = np.array([-d[1], d[0]]); r = larg / 2
A, B = A - d * r, B + d * r; L = np.linalg.norm(B - A)  # A, B = bords extrêmes
yy, xx = np.mgrid[0:H, 0:W]; G = np.stack([xx, yy], -1).astype(np.float32) - A
PP = G @ d; QQ = G @ nrm; cp = np.clip(PP, r, L - r); dist = np.sqrt((PP - cp) ** 2 + QQ ** 2)
fill = dist <= r - 5; soft = cv2.GaussianBlur(fill.astype(np.float32), (0, 0), 1.0)[..., None]
wf = (hsv[..., 1] < 55) & (dist <= r - 2); Wt = cv2.GaussianBlur(wf.astype(np.float32), (0, 0), 8)
bgc = cv2.GaussianBlur(k * wf[..., None], (0, 0), 8) / np.maximum(Wt[..., None], 1e-3)
clean = k * (1 - soft) + bgc * soft
up = d if d[1] < 0 else -d; a = np.degrees(np.arctan2(-up[1], up[0])); mid = A + d * L / 2
f = ImageFont.truetype('/home/user/mes-videos-amine-ia/outils/polices/Poppins-Bold.ttf', max(8, int(larg * 0.46)))
bb = f.getbbox(T); im = Image.new('L', (bb[2] + 8, bb[3] + 8), 0); ImageDraw.Draw(im).text((4, 4), T, font=f, fill=255)
im = im.resize((int(L * 0.82), im.height), Image.LANCZOS)
big = Image.new('L', (int(L * 1.3), int(L * 1.3)), 0); big.paste(im, ((big.width - im.width) // 2, (big.height - im.height) // 2))
Al = np.asarray(big.rotate(a, resample=Image.BICUBIC), np.float32) / 255
full = np.zeros((H + 2 * big.height, W + 2 * big.width), np.float32); h, w = Al.shape
px, py = int(round(mid[0] - w / 2)) + big.width, int(round(mid[1] - h / 2)) + big.height
full[py:py + h, px:px + w] = Al; full = full[big.height:big.height + H, big.width:big.width + W] * fill
cv2.imwrite(out, np.clip(clean * (1 - full[..., None]) + tc * full[..., None], 0, 255).astype(np.uint8)); print('écrit :', out)
