"""EXEMPLE (pub 44 ChoosePulse, 17/12/2026) : les numéros d'images, RECTS et FEN sont ceux de cette vidéo ; les changer pour une autre.
Sachet de chocolat (images 802-851) : nom de marque + logo rouge + petit texte remplacés par un dégradé lisse calculé
sur la surface crème autour (comme le plateau en bois de la vidéo 36), au lieu de LaMa (tache grise, couture au bord).
Suivi du sachet image par image (corrélation de phase par rapport à l'image 826).
Usage : python3 sac_degrade.py src.mp4 sortie_patch.mp4 [--test 802,826,851]  -> 50 images (802-851), sans perte."""
import os, subprocess, sys, numpy as np, cv2
from scipy import ndimage as nd

W, H = 720, 1280
A, B, REF = 802, 851, 826
RECTS = [[74, 410, 108, 442], [46, 420, 88, 454], [20, 434, 62, 470]]   # zone du texte sur l'image 826
MARGE = 6
FEN = (0, 360, 220, 520)   # fenêtre de suivi (sachet, tasse, table)


def lire(f):
    p = subprocess.Popen(['ffmpeg', '-v', 'error', '-i', f, '-vf', f"select='between(n\\,{A}\\,{B})'", '-fps_mode', 'passthrough',
                          '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], stdout=subprocess.PIPE)
    while True:
        b = p.stdout.read(W * H * 3)
        if len(b) < W * H * 3:
            break
        yield np.frombuffer(b, np.uint8).reshape(H, W, 3).copy()


def gris(im):
    x0, y0, x1, y1 = FEN
    return cv2.cvtColor(im[y0:y1, x0:x1], cv2.COLOR_RGB2GRAY).astype(np.float32)


def poly(xs, ys):
    return np.stack([np.ones_like(xs), xs, ys, xs * xs, xs * ys, ys * ys], 1)


def ajuste(f, sel, cibles, iters=3):
    """Dégradé de degré 2 (par canal) ajusté sur les pixels sel, robuste (on retire les pixels trop sombres), évalué sur cibles."""
    ys, xs = np.nonzero(sel)
    garde = np.ones(len(ys), bool)
    for _ in range(iters):
        M = poly((xs[garde] - 60) / 60.0, (ys[garde] - 440) / 40.0)
        co = [np.linalg.lstsq(M, f[ys[garde], xs[garde], c], rcond=None)[0] for c in range(3)]
        pred = np.stack([poly((xs - 60) / 60.0, (ys - 440) / 40.0) @ co[c] for c in range(3)], 1)
        res = (f[ys, xs] - pred).mean(1)
        garde = res > -12
    ty, tx = np.nonzero(cibles)
    Mt = poly((tx - 60) / 60.0, (ty - 440) / 40.0)
    return ty, tx, np.stack([Mt @ co[c] for c in range(3)], 1)


POLY = [(104, 415), (80, 413), (58, 413), (50, 419), (47, 427), (36, 431), (32, 440), (32, 452), (36, 461), (46, 463),
        (66, 453), (80, 448), (90, 442), (99, 436), (106, 429), (107, 420)]   # nom + logo + petit texte, image 826


def membrane(f, m):
    """Remplit m par la solution de Laplace (surface la plus lisse qui touche exactement les bords) : aucune tache, aucun bord."""
    from scipy.sparse import lil_matrix
    from scipy.sparse.linalg import spsolve
    ys, xs = np.nonzero(m)
    idx = -np.ones(m.shape, int); idx[ys, xs] = np.arange(len(ys))
    A = lil_matrix((len(ys), len(ys))); bvec = np.zeros((len(ys), 3))
    for k, (y, x) in enumerate(zip(ys, xs)):
        A[k, k] = 4
        for yy, xx in ((y - 1, x), (y + 1, x), (y, x - 1), (y, x + 1)):
            if m[yy, xx]:
                A[k, idx[yy, xx]] = -1
            else:
                bvec[k] += f[yy, xx]
    sol = spsolve(A.tocsr(), bvec)
    o = f.copy(); o[ys, xs] = sol
    return o


def traiter(im, dx, dy):
    from PIL import Image, ImageDraw
    m0 = Image.new('L', (W, H), 0)
    ImageDraw.Draw(m0).polygon([(x + dx, y + dy) for x, y in POLY], fill=255)
    zone = np.array(m0) > 0
    f = im.astype(np.float32)
    R, G, Bc = f[..., 0], f[..., 1], f[..., 2]
    luma = f @ np.array([0.299, 0.587, 0.114], np.float32)
    k = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (13, 13))
    chapeau = cv2.morphologyEx(luma, cv2.MORPH_CLOSE, k) - luma       # traits sombres fins (lettres, petit texte)
    logo = (R - G > 40) & (G - Bc < 45) & (R > 120)
    traits = zone & ((chapeau > 16) | logo)
    traits = nd.binary_opening(traits, np.ones((2, 1))) | nd.binary_opening(traits, np.ones((1, 2))) | (zone & logo)
    m = nd.binary_dilation(traits, iterations=2) & nd.binary_dilation(zone, iterations=2)
    out = np.clip(membrane(f, m) + 0.5, 0, 255).astype(np.uint8)
    return out, m


def main():
    src, sortie = sys.argv[1:3]
    os.makedirs('diag', exist_ok=True)
    test = [int(v) for v in sys.argv[sys.argv.index('--test') + 1].split(',')] if '--test' in sys.argv else None
    imgs = list(lire(src))
    ref = gris(imgs[REF - A])
    win = cv2.createHanningWindow((ref.shape[1], ref.shape[0]), cv2.CV_32F)
    dec = []
    for im in imgs:
        (dx, dy), _ = cv2.phaseCorrelate(ref, gris(im), win)
        dec.append((dx, dy))
    # lissage léger du suivi (pas de saut d'une image à l'autre)
    d = np.array(dec)
    d = np.stack([nd.uniform_filter1d(d[:, 0], 3, mode='nearest'), nd.uniform_filter1d(d[:, 1], 3, mode='nearest')], 1)
    if test is None:
        enc = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', '30', '-i', '-',
                                '-c:v', 'libx264', '-qp', '0', '-preset', 'ultrafast', '-pix_fmt', 'yuv444p', sortie], stdin=subprocess.PIPE)
    for k, im in enumerate(imgs):
        n = A + k
        o, m = traiter(im, d[k, 0], d[k, 1])
        if test is None:
            enc.stdin.write(o.tobytes())
        elif n in test:
            from PIL import Image
            z = lambda x: Image.fromarray(x[395:485, 0:130]).resize((520, 360), Image.LANCZOS)
            mm = np.repeat((m[..., None] * 255).astype(np.uint8), 3, 2)
            r = Image.new('RGB', (1570, 360)); r.paste(z(im), (0, 0)); r.paste(z(o), (525, 0)); r.paste(z(mm), (1050, 0))
            r.save(f'diag/sac_deg_{n}.png'); print(n, 'décalage %.1f %.1f' % (d[k, 0], d[k, 1]), 'pixels', int(m.sum()))
    if test is None:
        enc.stdin.close(); enc.wait(); print('fini', sortie, len(imgs), 'images')


main()
