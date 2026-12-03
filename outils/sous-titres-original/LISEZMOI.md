# Sous-titres au style de la pub d'origine (gratuit)

L'élève veut des sous-titres français **comme ceux de la pub d'origine** : texte blanc, petite ombre noire décalée, sans cadre ni fond, **en karaoké** : le mot dit s'allume en couleur (rose de la fiche), le reste en blanc (MB1470, 02/12/2026 : la v11 « fond sombre » refusée).
Pour que ce soit possible sans fond, il faut une base où les anciens sous-titres sont vraiment effacés sans flou : partir de la **vidéo HD** d'origine, effacer avec `outils/fond-reel/` (vrai fond des images voisines, LaMa seulement où ça bouge), lèvres (`outils/levres-ia/`), puis IA de netteté en 1080.

## Utilisation
```bash
python3 outils/sous-titres-original/sous_titres_original.py base_1080.mp4 fiche.json sortie.mp4 --debut 0 --test 140,300   # images d'essai
python3 outils/sous-titres-original/sous_titres_original.py base_1080.mp4 fiche.json sortie_video.mp4 --debut 0 --crf 20  # vidéo (sans son)
```
Puis ajouter le son (`-c:v copy`), sans recompresser l'image.
- Textes repris de la fiche : `rendu.textes` (entrées karaoké → cartes de sous-titres, accroche sans karaoké), `rendu.patches` (« Généré par IA », bandeaux d'offre).
- Police : `outils/polices/Montserrat-SemiBold.ttf` (OFL).
- Toujours comparer une image d'essai avec l'original, au même endroit, en grand (style, hauteur, taille), avant toute la vidéo.

Recette complète MB1470 HD (extrait 0-34,6 s, 02/12/2026) : `JOURNAL.md`.

## Option barre sombre (`--fond-sombre`, 03/12/2026)
Quand il reste un peu de flou là où les anciens sous-titres ont été effacés, l'élève a choisi la **barre sombre** : fond noir arrondi derrière chaque sous-titre, qui couvre aussi l'ancienne zone (0 €, environ 20 min pour 4 min 20).
```bash
python3 outils/sous-titres-original/sous_titres_original.py base_1080.mp4 fiche.json essai.mp4 --debut 0 --depuis 6720 --fin 7619 --fond-sombre sub_boxes.json --produit 4955-5055,6816-7782 --crf 18   # essai 30 s
python3 outils/sous-titres-original/sous_titres_original.py base_1080.mp4 fiche.json sortie_video.mp4 --debut 0 --fond-sombre sub_boxes.json --produit 4955-5055,6816-7782 --remplacer pot_refait.mp4:6829 --crf 20
```
- `sub_boxes.json` : boîtes des anciens sous-titres, image → x0,y0,x1,y1 en 360x640 (celles trouvées pour l'effacement).
- `--produit` : plages où le produit est à l'image : barre serrée autour des mots (le produit reste visible). Les bandeaux d'offre jaunes restent serrés aussi.
- `--remplacer seg.mp4:K` : plans refaits (pot de l'élève) posés à partir de l'image K, sans recompresser deux fois.
- Ne pas utiliser `fond_sombre_fini.py` sur une vidéo finie avec ce style d'ombre : il prend l'ombre décalée pour du flou et coupe des lettres.
