"""Effacer des objets du décor (citrouilles d'Halloween, sac, filigrane…) dans une vidéo, gratuitement.

LaMa (licence Apache 2.0, pubs autorisées), le même modèle que outils/effaceur.
Configuration JSON : liste de zones
  {"images": [a, b],                 # plage d'images (incluses) d'un même plan
   "rects": [[x0, y0, x1, y1], ...], # où chercher l'objet (pixels de la vidéo)
   "mode": "orange" | "rect",        # orange : seulement les pixels orange vif (citrouilles) ; rect : tout le rectangle
   "methode": "fixe" | "image",      # fixe : un seul effacement par plan, recollé sur chaque image (caméra fixe, pas de scintillement)
                                     # image : effacement refait sur chaque image (caméra qui bouge)
   "marge": 8}                       # agrandit le masque (pixels)
Usage : python effacer_objets.py entree.mp4 sortie.mp4 zones.json --modele big-lama.pt [--apercu a.jpg] [--seulement a-b]
"""
import argparse, json, subprocess, sys
import numpy as np
import cv2
import torch
from scipy import ndimage

VERSION = 'v1.1 (16/12/2026)'
torch.set_num_threads(int(__import__('os').environ.get('FILS', '1')))


def probe(f):
    r = json.loads(subprocess.run(['ffprobe', '-v', 'error', '-select_streams', 'v:0', '-show_entries',
                                   'stream=width,height,r_frame_rate,nb_frames', '-of', 'json', f],
                                  capture_output=True, text=True).stdout)['streams'][0]
    return r['width'], r['height'], r['r_frame_rate'], int(r.get('nb_frames') or 0)


def lire(f, W, H):
    p = subprocess.Popen(['ffmpeg', '-v', 'error', '-i', f, '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], stdout=subprocess.PIPE)
    n = W * H * 3
    while True:
        b = p.stdout.read(n)
        if len(b) < n:
            break
        yield np.frombuffer(b, np.uint8).reshape(H, W, 3).copy()


def masque_orange(img, rects, marge):
    H, W = img.shape[:2]
    m = np.zeros((H, W), bool)
    hsv = cv2.cvtColor(img, cv2.COLOR_RGB2HSV)  # H 0-180
    h, s, v = hsv[..., 0].astype(int), hsv[..., 1].astype(int), hsv[..., 2].astype(int)
    orange = (h >= 4) & (h <= 24) & (s > 110) & (v > 70)
    for x0, y0, x1, y1 in rects:
        z = np.zeros_like(m)
        z[y0:y1, x0:x1] = orange[y0:y1, x0:x1]
        z = ndimage.binary_opening(z, np.ones((3, 3)))
        z = ndimage.binary_closing(z, np.ones((9, 9)))
        z = ndimage.binary_fill_holes(z)
        m |= z
    if marge:
        m = cv2.dilate(m.astype(np.uint8), cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * marge + 1,) * 2)) > 0
    return m


def masque_rect(shape, rects, marge):
    m = np.zeros(shape[:2], bool)
    for x0, y0, x1, y1 in rects:
        m[max(0, y0 - marge):y1 + marge, max(0, x0 - marge):x1 + marge] = True
    return m


class Lama:
    def __init__(self, f):
        self.m = torch.jit.load(f, map_location='cpu').eval()

    def __call__(self, img, m, ctx=64):
        H, W = img.shape[:2]
        out = img.copy()
        lab, n = ndimage.label(cv2.dilate(m.astype(np.uint8), np.ones((2 * ctx + 1,) * 2, np.uint8)) > 0)
        for g in range(1, n + 1):
            mb = m & (lab == g)
            if not mb.any():
                continue
            ys, xs = np.where(mb)
            a, b = max(0, ys.min() - ctx), min(H, ys.max() + 1 + ctx)
            c, d = max(0, xs.min() - ctx), min(W, xs.max() + 1 + ctx)
            x_in, m_in = img[a:b, c:d], mb[a:b, c:d]
            hp, wp = ((x_in.shape[0] + 7) // 8) * 8, ((x_in.shape[1] + 7) // 8) * 8
            xp = np.pad(x_in, ((0, hp - x_in.shape[0]), (0, wp - x_in.shape[1]), (0, 0)), mode='symmetric')
            mp = np.pad(m_in, ((0, hp - m_in.shape[0]), (0, wp - m_in.shape[1])))
            x = torch.from_numpy(xp).permute(2, 0, 1)[None].float() / 255
            with torch.inference_mode():
                y = self.m(x, torch.from_numpy(mp).float()[None, None])
            y = (y.clamp(0, 1) * 255).byte()[0].permute(1, 2, 0).numpy()[:x_in.shape[0], :x_in.shape[1]]
            bord = cv2.GaussianBlur(m_in.astype(np.float32), (7, 7), 0)[..., None]
            out[a:b, c:d] = (y * bord + out[a:b, c:d] * (1 - bord)).astype(np.uint8)
        return out


def decalage(ref, img, m):
    """Décalage global (dx, dy) de img par rapport à ref, mesuré autour de l'objet (hors objet)."""
    ys, xs = np.where(m)
    H, W = m.shape
    a, b = max(0, ys.min() - 80), min(H, ys.max() + 80)
    c, d = max(0, xs.min() - 80), min(W, xs.max() + 80)
    g1 = cv2.cvtColor(ref[a:b, c:d], cv2.COLOR_RGB2GRAY).astype(np.float32)
    g2 = cv2.cvtColor(img[a:b, c:d], cv2.COLOR_RGB2GRAY).astype(np.float32)
    win = cv2.createHanningWindow((g1.shape[1], g1.shape[0]), cv2.CV_32F)
    (dx, dy), rep = cv2.phaseCorrelate(g1, g2, win)
    return dx, dy, rep


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('entree'); ap.add_argument('sortie'); ap.add_argument('zones')
    ap.add_argument('--modele', required=True)
    ap.add_argument('--apercu')
    ap.add_argument('--seulement', help='a-b : ne sortir que ces images (essai)')
    o = ap.parse_args()
    W, H, FPS, N = probe(o.entree)
    zones = json.load(open(o.zones))
    lama = Lama(o.modele)
    print('effacer_objets', VERSION, W, H, FPS, N, 'images', flush=True)
    a0, b0 = (0, 10 ** 9)
    if o.seulement:
        a0, b0 = map(int, o.seulement.split('-'))

    # 1) méthode fixe : image de référence de chaque zone, masque (union de quelques images), effacement unique
    frames_ref = {}
    besoins = set()
    for z in zones:
        if z.get('methode', 'fixe') == 'fixe':
            a, b = z['images']
            for k in np.linspace(a, b, 7).round().astype(int):
                besoins.add(int(k))
    for i, img in enumerate(lire(o.entree, W, H)):
        if i in besoins:
            frames_ref[i] = img
        if i > max(besoins, default=-1):
            break
    for z in zones:
        if z.get('methode', 'fixe') != 'fixe':
            continue
        a, b = z['images']
        ks = [int(k) for k in np.linspace(a, b, 7).round().astype(int)]
        ref_i = ks[3]
        ref = frames_ref[ref_i]
        if z.get('mode', 'orange') == 'orange':
            m = np.zeros((H, W), bool)
            for k in ks:   # l'objet peut bouger un peu : union recalée sur la référence
                mk = masque_orange(frames_ref[k], z['rects'], z.get('marge', 8))
                if mk.any():
                    dx, dy, _ = decalage(ref, frames_ref[k], mk)
                    M = np.float32([[1, 0, -dx], [0, 1, -dy]])
                    mk = cv2.warpAffine(mk.astype(np.uint8), M, (W, H), flags=cv2.INTER_NEAREST) > 0
                m |= mk
        else:
            m = masque_rect(ref.shape, z['rects'], z.get('marge', 0))
        z['_ref'], z['_m'] = ref, m
        z['_propre'] = lama(ref, m)
        print('zone', a, b, 'référence', ref_i, 'pixels', int(m.sum()), flush=True)

    enc = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', FPS,
                            '-i', '-', '-i', o.entree, '-map', '0:v', '-map', '1:a?', '-c:v', 'libx264', '-crf', '12',
                            '-preset', 'medium', '-pix_fmt', 'yuv420p', '-c:a', 'copy', '-shortest', o.sortie],
                           stdin=subprocess.PIPE)
    apercus = []
    for i, img in enumerate(lire(o.entree, W, H)):
        if i < a0:
            continue
        if i > b0:
            break
        out = img
        for z in zones:
            a, b = z['images']
            if not (a <= i <= b):
                continue
            if z.get('methode', 'fixe') == 'fixe':
                dx, dy, rep = decalage(z['_ref'], out, z['_m'])
                M = np.float32([[1, 0, dx], [0, 1, dy]])
                p = cv2.warpAffine(z['_propre'], M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
                mm = cv2.warpAffine(z['_m'].astype(np.float32), M, (W, H), flags=cv2.INTER_LINEAR)
                mm = cv2.GaussianBlur(mm, (9, 9), 0)[..., None]
                out = (p * mm + out * (1 - mm)).astype(np.uint8)
            else:
                if z.get('mode', 'orange') == 'orange':
                    m = masque_orange(out, z['rects'], z.get('marge', 8))
                else:
                    m = masque_rect(out.shape, z['rects'], z.get('marge', 0))
                if m.any():
                    out = lama(out, m, ctx=z.get('ctx', 64))
        enc.stdin.write(out.tobytes())
        if o.apercu and any(abs(i - (z['images'][0] + z['images'][1]) // 2) == 0 for z in zones):
            apercus.append(np.hstack([img, out]))
        if i % 100 == 0:
            print('image', i, flush=True)
    enc.stdin.close(); enc.wait()
    if o.apercu and apercus:
        h = max(a.shape[0] for a in apercus)
        g = np.vstack([cv2.resize(a, (a.shape[1] * 640 // a.shape[0], 640)) for a in apercus]) if len(apercus) < 2 else \
            np.hstack([cv2.resize(a, (a.shape[1] * 640 // a.shape[0], 640)) for a in apercus])
        cv2.imwrite(o.apercu, cv2.cvtColor(g, cv2.COLOR_RGB2BGR), [cv2.IMWRITE_JPEG_QUALITY, 90])
    print('FINI', o.sortie, flush=True)


if __name__ == '__main__':
    main()
