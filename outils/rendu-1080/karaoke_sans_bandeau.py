"""Sous-titres karaoké SANS bandeau : texte blanc à ombre/contour, comme les sous-titres d'origine effacés,
et le mot en train d'être dit écrit en couleur (ex. le rose de la marque de l'élève).
Usage : python3 karaoke_sans_bandeau.py travail/<REF> [--couleur 216,27,96]
- Style lu dans fiche.rendu.sous_titres (mode "mots", y, taille, police, graisse, trait, decalage, flou, interligne, max_car_ligne…),
  mêmes morceaux et mêmes coupures de ligne que rendu.py ; temps des mots = alignement de la voix finale (tts/<id>.json).
- Écrit fiche.rendu.textes (entrées marquées "karaoke": true, remplacées à chaque lancement ; les autres textes sont gardés),
  range le style dans fiche.rendu.sous_titres_karaoke (rendu.py ne dessine plus les sous-titres lui-même)
  et écrit cues_final.json, à copier en cues.json APRÈS rendu.py (il l'écrase) pour controle.py.
Ensuite : rendu_memoire.py (outils/rendu-1080/), à la place de rendu.py (beaucoup de textes)."""
import sys, os, json, argparse
sys.path.insert(0, '/home/user/amine-monteur-video-ia/amine/scripts')
import rendu

p = argparse.ArgumentParser(); p.add_argument('d'); p.add_argument('--couleur', default='216,27,96'); A = p.parse_args(); d = A.d
f = json.load(open(os.path.join(d, 'fiche.json'), encoding='utf-8')); an = json.load(open(os.path.join(d, 'analyse.json')))
fps, N, W = an['fps'], an['images'], an['largeur']
R = f['rendu']; st = R.get('sous_titres') or R.get('sous_titres_karaoke')
if not st: raise SystemExit("fiche.rendu.sous_titres absent : il donne le style des sous-titres")
KA = [int(x) for x in A.couleur.split(',')]
cues = rendu.fabrique_cues(d, f, st, fps, N)  # [image début, image fin, texte]
for c1, c2 in zip(cues[:-1], cues[1:]):  # un sous-titre court allongé à 8 images ne doit pas déborder sur le suivant (2 textes l'un sur l'autre)
    c1[1] = min(c1[1], c2[0] - 1)
ex = set(st.get('ids_exclus', []))
mots = []
for l in f['lignes']:
    if l['id'] in ex: continue
    al = json.load(open(os.path.join(d, 'tts', l['id'] + '.json')))
    for w in rendu.mots_de(al): mots.append([w[0], l['debut'] + w[1], l['debut'] + w[2]])

T = st.get('taille', 36); G = st.get('graisse', 700); POL = st.get('police'); IL = st.get('interligne', 1.28)
ycen = st.get('y', int(an['hauteur'] * 0.8)); mcl = st.get('max_car_ligne', 30)
F, _ = rendu.ajuste('M', 10 ** 6, T, G, nom=POL)
base = {"karaoke": True, "taille": T, "graisse": G, "couleur_ombre": st.get('couleur_ombre', [0, 0, 0]), "decalage": st.get('decalage', [1, 2]),
        "flou": st.get('flou', 2.0), "trait": st.get('trait', 3), "largeur": 10 ** 6, "interligne": IL, "police": POL}
blanc = st.get('couleur', [255, 255, 255])
P = []; k = 0; cues_final = []; cles = set(); doublons = 0
for a, b, txt in cues:
    # mots de ce sous-titre (dans l'ordre de la voix)
    ws = []; acc = ''
    while k < len(mots) and acc != txt:
        ws.append(mots[k]); acc = ' '.join(m[0] for m in ws); k += 1
    if acc != txt: raise SystemExit(f"mots introuvables pour le sous-titre « {txt} » (trouvé « {acc} »)")
    toks = [(t, i) for i, m in enumerate(ws) for t in m[0].split(' ')]  # (morceau, n° du mot)
    lignes = rendu.coupe(txt, mcl); L = []; j = 0
    for li in lignes:
        n = len(li.split(' ')); L.append(toks[j:j + n]); j += n
    lh = int(T * IL); y0 = ycen - lh * (len(L) - 1) / 2
    debuts = [max(a, min(b, round(m[1] * fps))) for m in ws]
    bornes = sorted(set([a] + debuts + [b + 1]))
    for s, e in zip(bornes[:-1], bornes[1:]):
        e -= 1
        if e < s: continue
        act = max([i for i, dd in enumerate(debuts) if dd <= s], default=None)
        for n_l, ligne in enumerate(L):
            y = round(y0 + n_l * lh); txt_l = ' '.join(t for t, _ in ligne); x0 = W / 2 - F.getlength(txt_l) / 2
            groupes = []  # (texte, couleur) dans l'ordre
            for t, i in ligne:
                c = KA if i == act else blanc
                if groupes and groupes[-1][1] == c: groupes[-1][0].append(t)
                else: groupes.append([[t], c])
            pos = 0
            for g, c in groupes:
                piece = ' '.join(g); avant = ' '.join(t for t, _ in ligne[:pos]); pos += len(g)
                xd = x0 + (F.getlength(avant + ' ') if avant else 0)
                cle = (s, piece)
                if cle in cles: doublons += 1
                cles.add(cle)
                P.append(dict(base, images=[s, e], lignes=[piece], x=round(xd + F.getlength(piece) / 2, 1), y=y, couleur=list(c)))
    cues_final.append([a, b, txt])
R['textes'] = [t for t in R.get('textes', []) if not t.get('karaoke')] + P
R['sous_titres_karaoke'] = st; R.pop('sous_titres', None)
json.dump(f, open(os.path.join(d, 'fiche.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
json.dump(cues_final, open(os.path.join(d, 'cues_final.json'), 'w', encoding='utf-8'), ensure_ascii=False)
print(f"{len(cues_final)} sous-titres, {len(P)} textes karaoké, couleur {KA}" + (f" ; ATTENTION {doublons} morceaux identiques au même début (cache de rendu.py)" if doublons else ''))
