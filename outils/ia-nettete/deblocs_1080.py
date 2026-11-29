"""Enlève les petits carrés (compression de l'effaceur) que l'IA de netteté a rendus nets sur le tableau, HORS bande des sous-titres.
L'IA a reçu la vidéo nettoyée entière (sortie Vmake recompressée, carrés de 8 px partout) au lieu de la source hors bande.
Correction : on remplace la partie lisse (basses fréquences) de la base par celle de la source agrandie, là où l'écart est petit
(les carrés : quelques niveaux) ; on garde la netteté (hautes fréquences) de l'IA. Les vrais écarts (texte refait, étiquette, ajouts à la craie)
sont grands et ne sont pas touchés. Jamais dans la bande des sous-titres ni dans les rectangles des sous-titres d'origine.
Usage : python3 deblocs_1080.py <base_1080.mp4> <src_720.mp4> <vmake_zones.json> <sortie.mp4> [--test n1,n2 --dossier D]"""
import json, subprocess, sys, argparse
import numpy as np
from scipy import ndimage as nd
from PIL import Image
ap = argparse.ArgumentParser(); ap.add_argument('base'); ap.add_argument('src'); ap.add_argument('zones'); ap.add_argument('sortie')
ap.add_argument('--test'); ap.add_argument('--dossier', default='.'); ap.add_argument('--sigma', type=float, default=5.0)
ap.add_argument('--coring', type=float, default=2.5); ap.add_argument('--seuil', type=float, default=10); ap.add_argument('--plage', help='a-b : seulement les images a à b-1 (pour calculer en plusieurs morceaux en parallèle)'); A = ap.parse_args()
W, H = 1080, 1920; B0, B1 = 1240, 1500
ZONES = {int(k): v for k, v in json.load(open(A.zones))['zones'].items()}


def corriger(b, s, n):
    bf = b.astype(np.float32)
    su = np.asarray(Image.fromarray(s).resize((W, H), Image.BICUBIC), np.float32)
    sg = A.sigma
    diff = su - bf
    # seulement le motif des carrés (échelle de quelques pixels), jamais la lumière d'ensemble : la base garde son ton partout,
    # sinon la bande des sous-titres (non corrigée) ressort comme un rectangle plus sombre
    D = nd.gaussian_filter(diff, (sg, sg, 0)) - nd.gaussian_filter(diff, (20, 20, 0))
    m = np.abs(D).max(-1)
    w = np.clip(1 - (m - A.seuil) / 6, 0, 1)                # petits écarts seulement (carrés), pas les vrais changements
    ex = np.zeros((H, W), bool); ex[B0:B1] = True
    for x0, y0, x1, y1 in ZONES.get(n, []):
        ex[max(0, int(y0 * 1.5) - 30):int(y1 * 1.5) + 30, max(0, int(x0 * 1.5) - 30):int(x1 * 1.5) + 30] = True
    w = w * (1 - nd.gaussian_filter(ex.astype(np.float32), 8))
    w = nd.gaussian_filter(w, 3)
    out = bf + D * w[..., None]
    # bords de carrés restants : on adoucit les tout petits détails (pas les traits de craie)
    if A.coring > 0:
        lisse = nd.gaussian_filter(out, (1.2, 1.2, 0)); hf = out - lisse
        a = np.abs(hf).max(-1)
        k = np.clip((a - A.coring) / A.coring, 0, 1)[..., None]
        out = lisse + hf * (k + (1 - k) * (1 - w[..., None]))
    return np.clip(out + 0.5, 0, 255).astype(np.uint8)


def lire(v, n, ww, hh):
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', v, '-vf', f"select='eq(n\\,{n})'", '-frames:v', '1', '-fps_mode', 'passthrough',
                          '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], capture_output=True).stdout
    return np.frombuffer(raw, np.uint8).reshape(hh, ww, 3)


if A.test:
    for n in [int(v) for v in A.test.split(',')]:
        b = lire(A.base, n, W, H); s = lire(A.src, n, 720, 1280); o = corriger(b, s, n)
        Image.fromarray(np.hstack([b, o])).save(f'{A.dossier}/d{n}.png'); print(n)
    sys.exit()
P0, P1 = (int(v) for v in A.plage.split('-')) if A.plage else (0, 10 ** 7)
sel = ['-vf', f"select='between(n\\,{P0}\\,{P1 - 1})'", '-fps_mode', 'passthrough'] if A.plage else []
lb = subprocess.Popen(['ffmpeg', '-v', 'error', '-i', A.base] + sel + ['-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], stdout=subprocess.PIPE)
ls = subprocess.Popen(['ffmpeg', '-v', 'error', '-i', A.src] + sel + ['-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], stdout=subprocess.PIPE)
ec = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', '24', '-i', '-',
                      '-c:v', 'libx264', '-crf', '12', '-preset', 'fast', '-pix_fmt', 'yuv420p', A.sortie], stdin=subprocess.PIPE)
n = P0
while True:
    x = lb.stdout.read(W * H * 3); s = ls.stdout.read(720 * 1280 * 3)
    if len(x) < W * H * 3: break
    if len(s) == 720 * 1280 * 3:
        x = corriger(np.frombuffer(x, np.uint8).reshape(H, W, 3), np.frombuffer(s, np.uint8).reshape(1280, 720, 3), n).tobytes()
    ec.stdin.write(x); n += 1
ec.stdin.close(); ec.wait(); print(f'{A.sortie} : {n - P0} images')
