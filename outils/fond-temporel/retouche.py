"""Dernière retouche de la bande des sous-titres, faite APRÈS l'IA de netteté (sans la refaire).
Problème : là où fond_temporel.py a repris le vrai fond par carrés de 8 px, de petites différences de lumière avec l'image Vmake
dessinent parfois des carrés visibles ou une tache (souvent près de la main) ; il reste aussi quelques points sombres isolés.
Méthode (en 720, sur la vidéo nettoyée qui a servi à la base 1080) :
  E = nettoyée - Vmake ; on retire la partie lisse de E (lumière, taches larges) et on garde la texture fine (le vrai tableau),
  puis on bouche les points sombres (points.py). La correction (nouvelle - ancienne) est agrandie x1,5 et ajoutée à la base 1080.
Jamais là où l'image Vmake contient encore un sous-titre (fuite) : là, la version nettoyée est déjà la bonne.
Usage : python3 retouche.py <nettoyee_720.mp4> <vmake_720.mp4> <src_720.mp4> <vmake_zones.json> <base_1080.mp4> <sortie_1080.mp4>
  Calcul en morceaux : PLAGE=a-b python3 retouche.py ... (sort seulement les images a à b-1), puis recoller avec ffmpeg -f concat -c copy."""
import json, subprocess, sys
import numpy as np
from scipy import ndimage as nd
ARGS = sys.argv[1:]
if len(ARGS) == 6: sys.argv = sys.argv[:1] + [ARGS[2], ARGS[1], ARGS[3], '/dev/null']  # fond_temporel lit src, vmake, zones à l'import
import fond_temporel as ft
from points import detecter, remplir

Y0, Y1 = 850, 976; HB = Y1 - Y0


def corriger(C, V, S, rects):
    """renvoie la bande corrigée (720) ; C nettoyée, V Vmake, S source"""
    zone = np.zeros((HB, 720), bool)
    for x0, y0, x1, y1 in rects:
        y0, y1 = max(y0, Y0) - Y0, min(y1, Y1) - Y0
        if y1 > y0: zone[max(0, y0 - 8):y1 + 8, max(0, x0 - 8):x1 + 8] = True
    if not zone.any(): return C
    fuite = nd.binary_dilation(ft.sous_titres(V), iterations=6)
    m = zone & ~fuite
    a = nd.gaussian_filter(m.astype(np.float32), 3)[..., None]
    E = C.astype(np.float32) - V.astype(np.float32)
    lisse = nd.gaussian_filter(E, (4, 4, 0))
    N = C.astype(np.float32) - lisse * a
    # là où la lumière du vrai fond s'écarte nettement de Vmake (carrés visibles, tache), on reprend Vmake
    ecart = np.abs(nd.gaussian_filter(E, (2.5, 2.5, 0))).mean(-1)
    mauvais = nd.binary_dilation((ecart > 4) & m, iterations=3)
    b = nd.gaussian_filter(mauvais.astype(np.float32), 2)[..., None] * a
    N = np.clip(N * (1 - b) + V.astype(np.float32) * b, 0, 255).astype(np.uint8)
    p = detecter(N, rects)
    if p.any(): N = remplir(N, p, 5)
    return N


if __name__ == '__main__':
    CL, VM, SR_, ZON, BASE, OUT = ARGS
    zones = {int(k): v for k, v in json.load(open(ZON))['zones'].items()}
    b7 = 720 * HB * 3; W, H = 1080, 1920; S_ = W * H * 3; y0h, y1h = int(Y0 * 1.5), int(Y1 * 1.5)
    import os
    P0, P1 = (int(v) for v in os.environ['PLAGE'].split('-')) if os.environ.get('PLAGE') else (0, 10 ** 7)
    selv = f"select='between(n\\,{P0}\\,{P1 - 1})'," if os.environ.get('PLAGE') else ''
    def lec(v, crop=True):
        vf = ['-vf', f'{selv}crop=720:{HB}:0:{Y0}', '-fps_mode', 'passthrough'] if crop else (['-vf', selv.rstrip(','), '-fps_mode', 'passthrough'] if selv else [])
        return subprocess.Popen(['ffmpeg', '-v', 'error', '-i', v] + vf + ['-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], stdout=subprocess.PIPE)
    lc, lv, ls, lb = lec(CL), lec(VM), lec(SR_), lec(BASE, False)
    ec = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', '24', '-i', '-',
                          '-c:v', 'libx264', '-qp', '0', '-preset', 'ultrafast', '-pix_fmt', 'yuv444p', OUT], stdin=subprocess.PIPE)
    n = P0; touches = 0
    while True:
        c = lc.stdout.read(b7); v = lv.stdout.read(b7); s = ls.stdout.read(b7); x = lb.stdout.read(S_)
        if len(x) < S_: break
        if len(c) == b7 and len(v) == b7 and zones.get(n) and not (3905 <= n <= 3955):
            C = np.frombuffer(c, np.uint8).reshape(HB, 720, 3); V = np.frombuffer(v, np.uint8).reshape(HB, 720, 3)
            N = corriger(C, V, None, zones[n])
            D = N.astype(np.float32) - C.astype(np.float32)
            if np.abs(D).max() > 1:
                D15 = nd.zoom(D, (1.5, 1.5, 1), order=1)[:y1h - y0h, :W]
                fr = np.frombuffer(x, np.uint8).reshape(H, W, 3).copy()
                fr[y0h:y1h] = np.clip(fr[y0h:y1h].astype(np.float32) + D15, 0, 255).astype(np.uint8)
                x = fr.tobytes(); touches += 1
        ec.stdin.write(x); n += 1
    ec.stdin.close(); ec.wait()
    print(f'{n} images, {touches} retouchées')
