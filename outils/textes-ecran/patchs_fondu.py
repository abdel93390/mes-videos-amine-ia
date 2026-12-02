"""Textes refaits (patchs de la fiche) qui suivent un FONDU AU NOIR de fin de vidéo.
Cas MYBEET 8 min 23 (02/12/2026) : les pastilles de la carte de fin étaient suivies image par image ; pendant le fondu final,
le suivi rapetissait les patchs et les pastilles polonaises (« 2+1 GRATIS », « 90 DNI GWARANCJI », « Link poniżej »)
revenaient sur la dernière seconde.
Ce script garde les patchs jusqu'au début du fondu, puis reprend le dernier patch de chaque texte à l'identique sur chaque image
du fondu, avec ses couleurs (fond et lettres) multipliées par la lumière de l'image (moyenne de l'image / moyenne avant le fondu).
Usage : python3 patchs_fondu.py <patchs.json> <source.mp4> <sortie.json> --debut 15044 [--fin 15085] [--apres 14669]
  patchs.json : liste de patchs comme rendu.patches de la fiche ({"images", "rect", "remplir", "rayon", "lignes"}).
  --debut : 1re image du fondu (lancer sans --debut pour voir la lumière des 120 dernières images et le trouver).
  --apres : seuls les patchs qui commencent à partir de cette image sont traités (la carte de fin).
  La source peut être dans n'importe quelle taille (seul le rapport de lumière compte)."""
import argparse, copy, json, subprocess
import numpy as np
P = argparse.ArgumentParser(); P.add_argument('patchs'); P.add_argument('source'); P.add_argument('sortie')
P.add_argument('--debut', type=int, default=0); P.add_argument('--fin', type=int, default=0); P.add_argument('--apres', type=int, default=0)
A = P.parse_args()
q = json.loads(subprocess.run(['ffprobe', '-v', 'error', '-select_streams', 'v:0', '-count_packets', '-show_entries',
                               'stream=width,height,nb_read_packets', '-of', 'json', A.source], capture_output=True, text=True).stdout)['streams'][0]
W, H, NB = q['width'], q['height'], int(q['nb_read_packets'])
def lumieres(idx):
    vf = "select='" + '+'.join(f'eq(n\\,{i})' for i in idx) + "'"
    r = subprocess.run(['ffmpeg', '-v', 'error', '-i', A.source, '-vf', vf, '-vsync', '0', '-f', 'rawvideo', '-pix_fmt', 'gray', '-'], capture_output=True).stdout
    return {i: np.frombuffer(r[u * W * H:(u + 1) * W * H], np.uint8).mean() for u, i in enumerate(idx)}
if not A.debut:
    for i, m in lumieres(list(range(NB - 120, NB))).items(): print(i, round(m, 1))
    raise SystemExit('choisis --debut : 1re image où la lumière baisse')
fin = A.fin or NB - 1
p = json.load(open(A.patchs)); garde = []; dernier = {}
for x in p:
    a, b = x['images']; t = ' / '.join(l['texte'] for l in x.get('lignes', []))
    if a >= A.apres and b >= A.debut:
        if a >= A.debut: continue
        x = dict(x, images=[a, A.debut - 1])
    garde.append(x)
    if a >= A.apres: dernier[t] = x
lum = lumieres(list(range(A.debut - 2, fin + 1))); ref = lum[A.debut - 2]
for n in range(A.debut, fin + 1):
    f = min(1.0, lum[n] / max(ref, 1e-6))
    for x in dernier.values():
        y = copy.deepcopy(x); y['images'] = [n, n]
        if isinstance(x.get('remplir'), list): y['remplir'] = [round(v * f, 1) for v in x['remplir']]
        for l in y.get('lignes', []): l['couleur'] = [round(v * f) for v in l.get('couleur', [20, 20, 20])]
        garde.append(y)
json.dump(garde, open(A.sortie, 'w'), ensure_ascii=False)
print(f'{len(p)} -> {len(garde)} patchs ; fondu {A.debut}-{fin} ; textes suivis : {list(dernier)}')
