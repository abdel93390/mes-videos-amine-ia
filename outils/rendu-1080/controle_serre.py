"""Fond serré (fond_sombre_fini.py --serre) : la zone effacée des anciens sous-titres se voit-elle à côté du fond ?
Usage : python3 controle_serre.py <finie.mp4> <origine.mp4> <zones.json> [--bande 1180,1560] [--pas 3] [--planche p.jpg]
- finie : la vidéo à sous-titres français (SANS fond), la même que celle donnée à fond_sombre_fini.py.
- origine : la pub d'origine (anciens sous-titres), même nombre d'images (n'importe quelle taille, même cadrage).
- zones.json : écrit par fond_sombre_fini.py --serre (boite = fond serré, boite_large = fond qui couvre l'ancienne zone).
Pour chaque sous-titre à fond serré, sur une image sur --pas : lettres de l'ancien sous-titre (blanc collé à du noir dans
l'origine), élargies de 8 px, hors du fond serré = zone effacée qui se verrait. Elle « se voit » si, comparée au décor
autour (anneau de 8 à 26 px), elle est lisse (netteté < 0,55), plus claire ou plus sombre (> 10 niveaux) ou s'il reste
des lettres (pixels bien plus clairs que le décor).
Écrit la liste des images à fond large pour --larges (a-b,c-d) et les mesures dans <zones>_controle.json."""
import argparse, json, subprocess, numpy as np
from scipy import ndimage as ndi
P = argparse.ArgumentParser(); P.add_argument('finie'); P.add_argument('origine'); P.add_argument('zones')
P.add_argument('--bande', default='1180,1560'); P.add_argument('--pas', type=int, default=3); P.add_argument('--planche', default='')
P.add_argument('--nettete', type=float, default=0.55); P.add_argument('--tache', type=float, default=10); P.add_argument('--restes', type=int, default=40)
P.add_argument('--aire', type=int, default=400)
A = P.parse_args()
B0, B1 = map(int, A.bande.split(',')); W = 1080; BH = B1 - B0
Z = json.load(open(A.zones)); segs = [s for s in Z['segments'] if s.get('serre')]
vise = {}
for i, s in enumerate(segs):
    for n in range(s['a'], s['fin_texte'] + 1, A.pas): vise[n] = i
def flux(path, vf):
    return subprocess.Popen(['ffmpeg', '-v', 'error', '-i', path, '-vf', vf, '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], stdout=subprocess.PIPE)
pr = json.loads(subprocess.run(['ffprobe', '-v', 'error', '-select_streams', 'v', '-show_entries', 'stream=width,height', '-of', 'json', A.origine], capture_output=True, text=True).stdout)['streams'][0]
k = pr['width'] / W
f1 = flux(A.finie, f'crop={W}:{BH}:0:{B0}')
f2 = flux(A.origine, f'crop={pr["width"]}:{int(BH * k)}:0:{int(B0 * k)},scale={W}:{BH}:flags=bicubic')
FS = W * BH * 3
def lum(a): return a.astype(np.float32) @ np.array([0.299, 0.587, 0.114], np.float32)
res = {}; ex = []
n = 0
while True:
    a = f1.stdout.read(FS); b = f2.stdout.read(FS)
    if len(a) < FS or len(b) < FS: break
    if n in vise:
        s = segs[vise[n]]
        fa = np.frombuffer(a, np.uint8).reshape(BH, W, 3); fb = np.frombuffer(b, np.uint8).reshape(BH, W, 3)
        lb = lum(fb); sb = fb.max(-1).astype(int) - fb.min(-1)
        ancien = (lb > 185) & (sb < 50) & ndi.maximum_filter(lb < 60, size=9)
        x0, y0, x1, y1 = s['boite']; X0, Y0, X1, Y1 = s['boite_large']
        hors = np.zeros((BH, W), bool); hors[Y0:Y1 + 1, X0:X1 + 1] = True; hors[y0:y1 + 1, x0:x1 + 1] = False
        E = ndi.binary_dilation(ancien, iterations=8) & hors
        if E.sum() >= A.aire:
            la = lum(fa)
            lap = np.abs(ndi.laplace(ndi.gaussian_filter(la, 0.8)))
            ring = ndi.binary_dilation(ancien, iterations=26) & ~ndi.binary_dilation(ancien, iterations=8) & ~ndi.binary_dilation(~hors, iterations=2)
            if ring.sum() > 200:
                net = float(lap[E].mean() / max(1e-3, lap[ring].mean()))
                tache = float(abs(np.median(la[E]) - np.median(la[ring])))
                restes = int((la[E] > np.percentile(la[ring], 98) + 40).sum())
                mauvais = net < A.nettete or tache > A.tache or restes > A.restes
                res.setdefault(vise[n], []).append((n, round(net, 2), round(tache, 1), restes, int(E.sum()), bool(mauvais)))
                if mauvais: ex.append((n, fa.copy(), E))
    n += 1
    if n % 1000 == 0: print('image', n, flush=True)
larges = []
for i, mes in res.items():
    if any(m[5] for m in mes): larges.append((segs[i]['a'], segs[i]['b']))
larges.sort()
print(f'{len(segs)} sous-titres à fond serré ; {len(res)} avec une zone effacée hors du fond ; {len(larges)} à garder en fond large')
for a, b in larges:
    i = next(j for j, s in enumerate(segs) if s['a'] == a)
    pires = sorted((m for m in res[i] if m[5]), key=lambda m: m[1])[:1]
    print(f'  {a / Z["fps"]:6.2f}-{b / Z["fps"]:6.2f} s : {pires}')
print('--larges', ','.join(f'{a}-{b}' for a, b in larges))
json.dump({'larges': larges, 'mesures': {str(segs[i]['a']): v for i, v in res.items()}}, open(A.zones.replace('.json', '_controle.json'), 'w'))
if A.planche and ex:
    from PIL import Image
    ex = ex[::max(1, len(ex) // 12)][:12]
    tuiles = []
    for (n, fa, E) in ex:
        t = fa.copy(); bord = E & ~ndi.binary_erosion(E, iterations=2); t[bord] = (255, 0, 0)
        tuiles.append(np.concatenate([fa, t], 1)[::2, ::2])
    Image.fromarray(np.concatenate(tuiles, 0)).save(A.planche)
