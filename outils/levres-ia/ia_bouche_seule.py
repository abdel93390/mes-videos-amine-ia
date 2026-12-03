"""IA de netteté sur la BOUCHE seulement, après les lèvres (au lieu de repasser toutes les images entières dans l'IA).
La base déjà passée à l'IA (ia-nettete) est gardée telle quelle ; seule la zone changée par MuseTalk (bouche, bas du visage) est
repassée dans le même modèle (Real-ESRGAN general-x4v3, int8 OpenVINO, entrée de taille libre) puis collée, bord adouci.
Environ 15 fois moins de calcul que l'image entière (MYBEET, 03/12/2026 : 6 872 images en quelques minutes au lieu d'environ 1 h).

Usage : ~/.cache/sr/env/bin/python ia_bouche_seule.py <base_720.mp4> <levres_720.mp4> <base_ia.mp4|liste.txt> <images.json> <modele_int8.xml> <sortie.mp4>
  base_720     : vidéo d'origine (celle donnée à MuseTalk et au recollage), ex. hd_full.mp4
  levres_720   : même vidéo, bouches recollées (recoller_meme_taille.py, sans perte)
  base_ia      : la base déjà en 1080 par l'IA (une vidéo, ou une liste concat ffmpeg de ses morceaux m000000.mp4…)
  images.json  : numéros des images à sortir (triés) ; la sortie contient ces images-là, dans cet ordre
                 (à donner à composer_hd_levres.py --base-levres sortie.mp4 --levres-images images.json)
  modele_int8  : le modèle calibré de la base (<base_ia>_int8.xml), pour une bouche qui a exactement le rendu du reste
Zone : écart > 3 entre levres_720 et base_720 (flou 1), plus grande tache élargie ; recadrage avec 24 px de contexte (calé sur
des nombres pairs : 720 -> 1080 = x1,5 tombe juste), sortie x4 du modèle réduite comme pour l'image entière (INTER_AREA).
Collage : masque élargi de 4 px, agrandi en 1080, adouci (flou 4). Sortie sans perte (qp 0, yuv444p)."""
import sys, os, json, subprocess, numpy as np, cv2
import openvino as ov
from scipy import ndimage as nd
B7, L7, BIA, IMG, XML, OUT = sys.argv[1:7]
VOULUES = json.load(open(IMG)); VS = set(VOULUES)
def taille(v):
    a = ['ffprobe', '-v', 'error', '-select_streams', 'v:0', '-show_entries', 'stream=width,height', '-of', 'csv=p=0']
    if v.endswith('.txt'): v = os.path.join(os.path.dirname(os.path.abspath(v)), next(l.split("'")[1] for l in open(v) if l.startswith('file')))
    o = subprocess.run(a + [v], capture_output=True, text=True).stdout.strip().split(',')
    return int(o[0]), int(o[1])
def flux(v, W, H):
    e = ['-f', 'concat', '-safe', '0', '-i', v] if v.endswith('.txt') else ['-i', v]
    q = subprocess.Popen(['ffmpeg', '-v', 'error'] + e + ['-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], stdout=subprocess.PIPE)
    while len(x := q.stdout.read(W * H * 3)) == W * H * 3: yield np.frombuffer(x, np.uint8).reshape(H, W, 3)
w, h = taille(B7); TW, TH = taille(BIA); S = TW / w
assert abs(S - TH / h) < 1e-6 and abs(S * 2 - round(S * 2)) < 1e-6, 'échelle 720 -> 1080 attendue (x1,5)'
cm = ov.Core().compile_model(XML, 'CPU', {'INFERENCE_PRECISION_HINT': 'bf16', 'PERFORMANCE_HINT': 'THROUGHPUT'})
NR = cm.get_property('OPTIMAL_NUMBER_OF_INFER_REQUESTS')
wr = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{TW}x{TH}', '-r', '30', '-i', '-',
                       '-c:v', 'libx264', '-qp', '0', '-preset', 'ultrafast', '-pix_fmt', 'yuv444p', OUT], stdin=subprocess.PIPE)
attente = {}; prets = {}; suivant = [0]; stats = {'sans': 0, 'px': 0}
def fini(req, i):
    fr, (x0, y0, x1, y1), al = attente.pop(i)
    o = np.clip(req.get_output_tensor(0).data[0].transpose(1, 2, 0) * 255 + 0.5, 0, 255).astype(np.uint8)
    X0, Y0, X1, Y1 = round(x0 * S), round(y0 * S), round(x1 * S), round(y1 * S)
    p = cv2.resize(o, (X1 - X0, Y1 - Y0), interpolation=cv2.INTER_AREA).astype(np.float32)
    r = fr[Y0:Y1, X0:X1].astype(np.float32); fr[Y0:Y1, X0:X1] = (r * (1 - al) + p * al + 0.5).astype(np.uint8)
    prets[i] = fr
def vide():
    while suivant[0] in prets: wr.stdin.write(prets.pop(suivant[0]).tobytes()); suivant[0] += 1
q = ov.AsyncInferQueue(cm, NR); q.set_callback(fini)
k = 0
for n, (b, l, ia) in enumerate(zip(flux(B7, w, h), flux(L7, w, h), flux(BIA, TW, TH))):
    if n not in VS: continue
    fr = ia.copy()
    d = nd.gaussian_filter(np.abs(l.astype(np.int16) - b.astype(np.int16)).max(-1).astype(np.float32), 1) > 3
    lab, nl = nd.label(d)
    if nl == 0:
        stats['sans'] += 1; prets[k] = fr; k += 1; vide(); continue
    t = np.bincount(lab.ravel())[1:]; m = lab == (1 + int(t.argmax()))
    m = nd.binary_fill_holes(nd.binary_dilation(m, iterations=4))
    ys, xs = np.nonzero(m)
    x0, x1 = max(0, (xs.min() - 24) // 2 * 2), min(w, (xs.max() + 25 + 1) // 2 * 2)
    y0, y1 = max(0, (ys.min() - 24) // 2 * 2), min(h, (ys.max() + 25 + 1) // 2 * 2)
    X0, Y0, X1, Y1 = round(x0 * S), round(y0 * S), round(x1 * S), round(y1 * S)
    al = cv2.resize(m[y0:y1, x0:x1].astype(np.float32), (X1 - X0, Y1 - Y0), interpolation=cv2.INTER_LINEAR)
    al = cv2.GaussianBlur(al, (0, 0), 4)[..., None]
    attente[k] = (fr, (x0, y0, x1, y1), al); stats['px'] += (x1 - x0) * (y1 - y0)
    q.start_async((l[y0:y1, x0:x1].astype(np.float32) / 255).transpose(2, 0, 1)[None].copy(), k)
    k += 1; vide()
    if k % 500 == 0: print(f'{k} images', flush=True)
q.wait_all(); vide(); wr.stdin.close(); wr.wait()
print(f'{k} images écrites (attendu {len(VOULUES)}) ; {stats["sans"]} sans bouche changée ; zone moyenne repassée à l\'IA : '
      f'{stats["px"] / max(1, k - stats["sans"]) / (w * h) * 100:.1f} % de l\'image')
