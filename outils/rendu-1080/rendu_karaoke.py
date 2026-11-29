"""Rendu avec sous-titres karaoké SANS bandeau (texte blanc à ombre comme l'original, le mot dit s'allume en couleur),
et avec l'économie de mémoire de rendu_memoire.py. La méthode du formateur (rendu.py) n'est pas modifiée : on la complète au lancement.
Usage : python3 rendu_karaoke.py travail/<REF>_1080 [--couleur 255,64,140]
- Les sous-titres sont ceux de rendu.sous_titres (mode « mots »), découpés en sous-intervalles mot par mot d'après l'alignement de la voix (tts/*.json).
- Écrit aussi cues_final.json (les sous-titres entiers, sans le découpage karaoké) : le copier en cues.json après le rendu pour controle.py."""
import sys, os, json, argparse
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
sys.path.insert(0, '/home/user/amine-monteur-video-ia/amine/scripts')
import rendu

p = argparse.ArgumentParser(); p.add_argument('d'); p.add_argument('--couleur', default='255,64,140')
p.add_argument('--fond-sombre', help="vmake_zones.json : fond sombre arrondi derrière chaque sous-titre, assez grand pour cacher la zone de l'ancien sous-titre effacé")
p.add_argument('--bande', default='840,990', help='y0,y1 (720) de la bande des anciens sous-titres'); p.add_argument('--opacite', type=float, default=0.8)
A = p.parse_args()
KC = tuple(int(x) for x in A.couleur.split(','))

# 1) mémoire : comme rendu_memoire.py
_init = rendu.Calque.__init__
def _init_econome(self, im):
    _init(self, im)
    if getattr(self, 'arr', None) is not None: self.arr = np.ascontiguousarray(self.arr).copy()
rendu.Calque.__init__ = _init_econome

# 2) sous-titres mot par mot
SEP = '\x1f'
_cues = rendu.fabrique_cues
BOITES = {}; CUE = [None]
def zones_bande():
    if not A.fond_sombre: return {}
    b0, b1 = (int(v) for v in A.bande.split(','))
    # seulement les anciens sous-titres : rectangles de hauteur normale, centrés dans la bande (pas les grandes zones de l'effaceur)
    z = {int(k): [[r[0], max(r[1], b0), r[2], min(r[3], b1)] for r in v if (r[3] - r[1]) <= 100 and b0 <= (r[1] + r[3]) / 2 <= b1]
         for k, v in json.load(open(A.fond_sombre))['zones'].items()}
    return {k: v for k, v in z.items() if v}
def fabrique_karaoke(d, f, st, fps, N):
    cues = _cues(d, f, st, fps, N)
    Z = zones_bande()
    if Z:
        K = 1080 / 720 if rendu.__dict__.get('W_SORTIE') is None else rendu.W_SORTIE / 720
        # un ancien sous-titre visible sans sous-titre français : on prolonge le sous-titre d'avant (au plus 2 s) pour garder le fond
        for i in range(len(cues)):
            a, b, t = cues[i]; nxt = cues[i + 1][0] if i + 1 < len(cues) else N
            trou = [n for n in range(int(b) + 1, int(nxt)) if n in Z]
            if trou and trou[-1] - int(b) <= 48: cues[i][1] = min(nxt - 1, trou[-1] + 2)
        for i, (a, b, t) in enumerate(cues):
            rs = [r for n in range(int(a), int(b) + 1) for r in Z.get(n, [])]
            if rs:
                BOITES[i] = (min(r[0] for r in rs) * K, min(r[1] for r in rs) * K, max(r[2] for r in rs) * K, max(r[3] for r in rs) * K)
            else: BOITES[i] = None
        cues = [[a, b, f'{i}\x1e{t}'] for i, (a, b, t) in enumerate(cues)]
    json.dump([[a, b, t.split('\x1e', 1)[-1]] for a, b, t in cues], open(os.path.join(d, 'cues_final.json'), 'w'), ensure_ascii=False)
    ex = set(st.get('ids_exclus', [])); mots = []
    for l in f['lignes']:
        if l['id'] in ex: continue
        al = json.load(open(os.path.join(d, 'tts', l['id'] + '.json')))
        for w in rendu.mots_de(al): mots.append([w[0], l['debut'] + w[1], l['debut'] + w[2]])
    out = []; k = 0
    for a, b, t in cues:
        pre = ''
        if '\x1e' in t: ci, t = t.split('\x1e', 1); pre = ci + '\x1e'
        ws = t.split(); n = len(ws)
        # retrouver ces mots dans la suite des mots de la voix
        j = k
        while j < len(mots) and mots[j][0] != ws[0]: j += 1
        if j >= len(mots) or [m[0] for m in mots[j:j + n]] != ws:
            out.append([a, b, pre + t]); continue  # pas retrouvé : sous-titre sans karaoké
        deb = [max(a, round(mots[j + i][1] * fps)) for i in range(n)]
        for i in range(n):
            s = a if i == 0 else deb[i]; e = deb[i + 1] if i + 1 < n else b
            if e > s: out.append([s, e, f'{pre}{i}{SEP}{t}'])
        k = j + n
    return out
rendu.fabrique_cues = fabrique_karaoke

ACTIF = [None]
_coupe = rendu.coupe
def coupe_k(txt, mx):
    if '\x1e' in txt:
        ci, txt = txt.split('\x1e', 1); CUE[0] = int(ci)
    if SEP in txt:
        i, txt = txt.split(SEP, 1); ACTIF[0] = int(i)
    return _coupe(txt, mx)
rendu.coupe = coupe_k

_texte = rendu.texte_ombre
def texte_k(W, H, lignes, y, taille, graisse=700, couleur=(255, 255, 255), ombre=(0, 0, 0), decal=(1, 2), flou=2.0, trait=3, x=None,
            interligne=1.08, largeur=590, police_nom=None, fond=None):
    act = ACTIF[0]; ACTIF[0] = None; ci = CUE[0]; CUE[0] = None
    boite = BOITES.get(ci) if ci is not None else None
    if (act is None and not BOITES) or fond is not None or any(rendu.EMOJI.search(l) for l in lignes):
        return _texte(W, H, lignes, y, taille, graisse, couleur, ombre, decal, flou, trait, x, interligne, largeur, police_nom, fond)
    act = -1 if act is None else act
    x = W / 2 if x is None else x
    f, taille = rendu.ajuste(max(lignes, key=len), largeur, taille, graisse, nom=police_nom)
    base = Image.new('RGBA', (W, H), (0, 0, 0, 0)); sh = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(base); ds = ImageDraw.Draw(sh)
    lh = int(taille * interligne); y0 = y - lh * (len(lignes) - 1) / 2; k = 0
    for n, l in enumerate(lignes):
        yy = y0 + n * lh
        ds.text((x + decal[0], yy + decal[1]), l, font=f, fill=(*ombre, 215), anchor='mm', stroke_width=trait, stroke_fill=(*ombre, 215))
        ws = l.split(' ')
        if k <= act < k + len(ws):
            gauche = x - f.getlength(l) / 2; cx = gauche
            for i, w in enumerate(ws):
                d.text((cx, yy), w, font=f, fill=(*(KC if k + i == act else couleur), 255), anchor='lm')
                cx += f.getlength(w + ' ')
        else:
            d.text((x, yy), l, font=f, fill=(*couleur, 255), anchor='mm')
        k += len(ws)
    if not BOITES: sh = sh.filter(ImageFilter.GaussianBlur(flou))   # sur fond sombre : contour franc, jamais d'ombre floue (règle de l'élève)
    out = Image.alpha_composite(sh, base)
    if BOITES:
        # fond sombre arrondi : couvre le texte ET toute la zone de l'ancien sous-titre (jamais de flou visible autour)
        lw = max(f.getlength(l) for l in lignes); hh = lh * (len(lignes) - 1) + taille
        bx0, by0, bx1, by1 = x - lw / 2 - 30, y0 - taille / 2 - 18, x + lw / 2 + 30, y0 + hh - taille / 2 + 18
        if boite:
            bx0, by0, bx1, by1 = min(bx0, boite[0] - 14), min(by0, boite[1] - 12), max(bx1, boite[2] + 14), max(by1, boite[3] + 12)
        bx0, bx1 = max(10, bx0), min(W - 10, bx1)
        fd = Image.new('RGBA', (W, H), (0, 0, 0, 0))
        ImageDraw.Draw(fd).rounded_rectangle([bx0, by0, bx1, by1], radius=28, fill=(12, 12, 12, int(255 * A.opacite)))
        out = Image.alpha_composite(fd, out)
    return rendu.Calque(out)
rendu.texte_ombre = texte_k

if __name__ == '__main__':
    sys.argv = ['rendu.py', A.d]
    rendu.main()
