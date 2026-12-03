"""Extrait de la v05 les textes fixes du plan de fin (badges) en calque couleur + alpha, et les boîtes des sous-titres.
Sortie : calques.npz (C, A par ligne de badge), boites.json"""
import numpy as np, cv2, json, sys
K = sys.argv[1]
F = np.load(f'{K}/v05_shot.npy', mmap_mode='r')   # images 9735..9991 (BGR)
N0 = 9735
late = np.asarray(F[9810 - N0:], np.float32)
sd = late.std(0).max(-1); md = np.median(late, 0)
B, G, R = md[..., 0], md[..., 1], md[..., 2]
lum = 0.114 * B + 0.587 * G + 0.299 * R
rouge = (R - G > 80) & (R > 140)
blanc = (lum > 190) & (md.max(-1) - md.min(-1) < 50)
jaune = (R > 170) & (G > 140) & (B < 120) & (R - B > 100)
lignes = {'offerte': (180, 335, 9766), 'garantie': (335, 450, 9781), 'lien': (1580, 1730, 9797)}
sortie = {}
for nom, (y0, y1, t0) in lignes.items():
    s = sd[y0:y1]; coul = (rouge | blanc | jaune)[y0:y1] & (s < 7)
    nl, lab, st, _ = cv2.connectedComponentsWithStats(coul.astype(np.uint8), 8)
    core = np.zeros_like(coul)
    for i in range(1, nl):
        if st[i, 4] >= 30: core |= lab == i
    zone = cv2.dilate(core.astype(np.uint8), cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (15, 15))) > 0
    fondm = ~zone
    num = cv2.GaussianBlur((s * fondm).astype(np.float32), (0, 0), 12); den = cv2.GaussianBlur(fondm.astype(np.float32), (0, 0), 12)
    sdb = np.maximum(num / np.maximum(den, 1e-3), 8)
    a = np.clip((1 - s / sdb) / 0.75, 0, 1)          # plein dès que l'écart-type tombe sous 1/4 de celui du fond
    a[s < 3] = 1.0
    a[~zone] = 0
    a = np.where(a < 0.12, 0, a)
    # garder seulement ce qui touche les lettres (pas des bouts de fond immobiles)
    m = (a > 0).astype(np.uint8); nl, lab, st, _ = cv2.connectedComponentsWithStats(m, 8)
    ok = np.zeros_like(m, bool)
    for i in range(1, nl):
        if (core & (lab == i)).any(): ok |= lab == i
    a[~ok] = 0
    c = md[y0:y1].copy()
    # couleur des pixels de bord : md = a*C + (1-a)*fond moyen  ->  C = (md - (1-a)*fond)/a
    fz = (a == 0).astype(np.float32)
    fm = np.stack([cv2.GaussianBlur(c[..., i] * fz, (0, 0), 10) for i in range(3)], -1) / np.maximum(cv2.GaussianBlur(fz, (0, 0), 10), 1e-3)[..., None]
    c = np.where((a > 0.95)[..., None], c, np.clip((c - (1 - a[..., None]) * fm) / np.maximum(a[..., None], 0.25), 0, 255))
    sortie[nom] = (y0, t0, c.astype(np.uint8), a.astype(np.float32))
    print(nom, 'pixels pleins', int((a > 0.9).sum()), 'bord', int(((a > 0) & (a <= 0.9)).sum()))
np.savez_compressed(f'{K}/calques.npz', **{f'{k}_c': v[2] for k, v in sortie.items()}, **{f'{k}_a': v[3] for k, v in sortie.items()},
                    meta=np.array([[v[0], v[1]] for v in sortie.values()]))
# aperçu : calques sur gris et sur vert
for nom, (y0, t0, c, a) in sortie.items():
    for fond in ([128, 128, 128], [40, 160, 40]):
        bg = np.zeros_like(c, np.float32) + fond
        o = (a[..., None] * c + (1 - a[..., None]) * bg).astype(np.uint8)
        cv2.imwrite(f'{K}/calque_{nom}_{fond[1]}.png', o)
# boîtes des sous-titres
KAR = json.load(open(f'{K}/../karaoke_plan.json'))['sous_titres']
subs = [(9755, 9784), (9790, 9839), (9841, 9892), (9894, 9947), (9948, 9987)]
y0, y1 = 1150, 1650; bx = []
for a_, b_ in subs:
    L = np.stack([np.asarray(F[n - N0][y0:y1], np.float32) @ np.array([0.114, 0.587, 0.299], np.float32) for n in range(a_, b_ + 1)])
    dark = (L.max(0) < 66).astype(np.uint8)
    dark = cv2.morphologyEx(dark, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_RECT, (25, 25)))   # lettres bouchées
    mots = [m['boite'] for s_ in KAR if s_['debut'] == a_ for m in s_['mots']]
    tx0, ty0 = min(m[0] for m in mots), min(m[1] for m in mots) - y0; tx1, ty1 = max(m[2] for m in mots), max(m[3] for m in mots) - y0
    def bord(prof, debut, pas):
        k = debut
        while 0 <= k + pas < len(prof) and prof[k + pas] > 0.7: k += pas
        return k
    rows = dark[:, tx0:tx1].mean(1); cols = dark[ty0:ty1, :].mean(0)
    yb0, yb1 = bord(rows, ty0, -1), bord(rows, ty1, 1); xb0, xb1 = bord(cols, tx0, -1), bord(cols, tx1, 1)
    bx.append({'debut': a_, 'fin': b_, 'texte': [tx0, ty0 + y0, tx1, ty1 + y0], 'boite': [int(xb0), int(yb0 + y0), int(xb1 + 1), int(yb1 + y0 + 1)]})
    print(a_, b_, bx[-1]['boite'])
json.dump(bx, open(f'{K}/boites.json', 'w'))
