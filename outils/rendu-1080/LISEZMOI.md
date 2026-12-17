# Rendu en 1080x1920 et vidéo comparative

## Rendu 1080 (règle de l'élève : toujours 1080x1920, la meilleure version dès la 1re livraison)
1. Travailler normalement dans `travail/<REF>` (taille de la source).
2. `python3 /home/user/mes-videos-amine-ia/outils/rendu-1080/passer_en_1080.py travail/<REF> travail/<REF>_1080`
3. Base agrandie : `~/.cache/sr/env/bin/python .../outils/ia-nettete/agrandir.py travail/<REF>/src.mp4 travail/<REF>_1080/src.mp4` (IA, conseillé),
   puis les photos produit en 1080 natif (`outils/photos-produit/inserer.py`).
4. `python3 /home/user/mes-videos-amine-ia/outils/rendu-1080/rendu_memoire.py travail/<REF>_1080` (à la place de `rendu.py` : même rendu, 50 fois moins de mémoire ; sinon un rendu 1080 avec beaucoup de textes, ex. karaoké, est tué sans message), puis `cp travail/<REF>_1080/cues_final.json travail/<REF>_1080/cues.json` et `controle.py`.
5. Envoyer la vidéo telle quelle dans la conversation (une seule compression, environ 200 Mo pour 8 min).

## Fin en une seule passe : karaoké à ombre (sous-titres d'origine effacés, pas de bandeau)
Quand la base est déjà finie (sous-titres d'origine effacés avec `outils/fond-reel/`, textes français posés, netteté IA en 1080) :
`python3 /home/user/mes-videos-amine-ia/outils/rendu-1080/finir_karaoke.py travail/<REF>_1080 base_ia.mp4 travail/<REF>_1080/<REF>_FR_9x16_v01.mp4 --couleur 216,27,96 --debut 118`
- Sous-titres identiques à ceux de rendu.py (mode « phrase », `scinder`, taille, ombre de la fiche), le mot dit en couleur.
- Ajoute aussi `rendu.textes` (accroche), coupe les `--debut` premières images (et le son), compresse UNE fois (crf de la fiche, 20).
- Remplace rendu.py + coupe + recompression : une compression de moins, environ 25 min pour 5 min 30 en `--preset slow`.
- Écrit `cues.json` décalé pour `controle.py` (mettre dans le dossier un `mix.wav` coupé pareil : `ffmpeg -ss <debut/fps> -i mix.wav`).
- Essai court d'abord : `--fin 700 --preset veryfast` (20 s), ou un passage précis avec `--essai A-B` ; puis regarder quelques images.
- Mot dit sur un fond déjà rose ou rouge : écrit tout seul en jaune (`--autre`).

## Karaoké sans bandeau (sous-titres blancs à ombre, comme l'original)
`python3 /home/user/mes-videos-amine-ia/outils/rendu-1080/rendu_karaoke.py travail/<REF>_1080 --couleur 255,64,140` à la place de rendu_memoire.py (il fait aussi l'économie de mémoire). Le mot dit s'allume en couleur, d'après l'alignement de la voix (`sous_titres.mode` « mots »). Ensuite `cp cues_final.json cues.json` avant controle.py. Testé sur FB1464 (28/11/2026) : 153 sous-titres, 1 seul sans karaoké (mot non retrouvé).

## Vidéo comparative (demandée par l'élève)
`bash /home/user/mes-videos-amine-ia/outils/rendu-1080/comparer.sh comparaison.mp4 "CONCURRENT" source.mp4 "AVANT" v01.mp4 "APRÈS (IA)" v02.mp4`
2 ou 3 parties synchronisées, son de la dernière vidéo.
Pubs courtes de concurrents (demande de l'élève, 09/12/2026) : toujours à 3, `"AMÉRICAINE" us.mp4 "CONCURRENT FR" fr.mp4 "NOTRE VERSION" nous.mp4`. Chaque vidéo est gardée en entier (la plus courte reste figée sur sa dernière image), sa durée est écrite dans l'étiquette et un compteur de secondes est en bas : l'élève voit tout de suite si la nôtre est plus courte ou s'il manque une scène.

## Vérification seconde par seconde (MES-REGLES.md)
`python3 /home/user/mes-videos-amine-ia/outils/rendu-1080/verifier.py original.mp4 traduit.mp4 travail/<REF>/verif --decalage <images coupées au début> --analyse travail/<REF>/analyse.json --exclure 0.62-0.80,0-0.08`
→ `secondes.txt` (netteté et écart d'image de chaque seconde, alertes) + `planche_XX.jpg` (« original | traduit », une paire par plan) à regarder entièrement. Environ 1 min pour 5 min de vidéo.
Mesurer la netteté (variance du laplacien) de chaque seconde, version traduite ramenée à la taille de l'original, bandeau exclu : sur MYBEET, 0,7 = 30 % de détails perdus (surtout la compression finale).
Puis une planche « original | traduit » par plan (image du milieu de chaque plan, 48 plans par planche) à regarder entièrement.

## Version courte pour tester en pub
`python3 /home/user/mes-videos-amine-ia/outils/rendu-1080/version_courte.py travail/<REF>_1080 travail/<REF>_1080/<REF>_FR_9x16_v01.mp4 courte.mp4 --phrases "L001-L003,L057,L066-L067,L080-L082,L098-L099:407.03,L112-L121"`
Garder : l'accroche, le cœur de l'histoire en 2 ou 3 phrases, le mécanisme, un résultat, et toute la fin produit / offre. Viser 60 à 90 s. Relire le texte affiché par le script avant d'envoyer (l'histoire doit rester compréhensible).

## Image de couverture
`python3 /home/user/mes-videos-amine-ia/outils/rendu-1080/couverture.py video.mp4 couverture.jpg --temps 31 --titre "…" --sous-titre "…" [--photo produit/img1.png] --recadre-4x5`
Titre tiré de l'accroche de la vidéo, sans promesse santé (pas de « soigne », « guérit »).

## Sous-titres karaoké SANS bandeau (sous-titres d'origine effacés)
Quand les sous-titres d'origine ont été effacés (effaceur, fond réel) et que l'élève veut le karaoké (mot dit en couleur) :
`python3 /home/user/mes-videos-amine-ia/outils/rendu-1080/karaoke_sans_bandeau.py travail/<REF>_1080 --couleur 216,27,96`
- Style pris dans `fiche.rendu.sous_titres` (texte blanc à ombre comme l'original, taille, police, coupures de ligne) ; le mot dit passe dans la couleur donnée (rose Betalia 216,27,96), calé sur l'alignement de la voix finale.
- Écrit `fiche.rendu.textes` (entrées `"karaoke": true`) et range le style dans `sous_titres_karaoke` ; puis `rendu_memoire.py`, puis `cp cues_final.json cues.json` et `controle.py`.
- Testé sur MYB3 (85 s) : 75 sous-titres, 545 textes. Choisi par l'élève le 28/11/2026 (« je préfère la version avec karaoké »).

## Carte de fin (produit de l'élève, offre, bouton)
`python3 /home/user/mes-videos-amine-ia/outils/rendu-1080/carte_fin.py derniere_image.png photo_produit.png carte.mp4 --recadre 20,60,720,1254 --offre "2 achetées + 1 offerte" --garantie "Satisfait ou remboursé 90 jours" --bouton "Commander"`
1,6 s par défaut (durée finale ≤ 102 % de la source) : fondu depuis la dernière image floutée, photo de la fiche, pastille de l'offre (couleur de la marque), garantie, bouton qui bat. À coller à la fin de la base vidéo AVANT le rendu (une seule compression), `analyse.json` (images, duree) et `mix.wav` (silence) allongés d'autant. Offre et garantie : seulement celles de la source et de la fiche produit.

## Accroche écrite, version 4:5, fond musical (essais du 28/11/2026)
- `accroche_ecrite.py <entree> <sortie> --titre "…" [--duree 3]` : gros titre dans le haut pendant les 3 premières secondes (pour ceux qui regardent sans le son).
- `version_4x5.sh <entree_9x16> <sortie_4x5>` : 1080x1350 pour le fil d'actualité, toute l'image gardée (badges compris) sur un fond flou.
- `musique_fond.py <entree> <sortie> [--ambiance douce|espoir] [--niveau -24]` : musique composée par le script (libre de droits, aucune réclamation possible), très bas, qui baisse encore quand la voix parle.
- Accroches multiples : `version_courte.py` avec un premier morceau différent (ex. « L055-L056,L001-L003,… » ou « L087-L088,L001-L003,… »).

## Version 3:4 (1080x1440) plein écran, sans fond flou : `version_3x4.py` (04/12/2026)
`python3 /home/user/mes-videos-amine-ia/outils/rendu-1080/version_3x4.py finie_9x16.mp4 finie_3x4.mp4 --apercu planche.jpg [--plans corrections.json]`
- Recadre la vidéo finie (toute la largeur, 1440 de haut) au lieu de la poser sur un fond flou : 480 px de hauteur en moins.
- Cadre choisi PLAN PAR PLAN (il ne change qu'aux coupes) : bande des sous-titres toujours gardée, partie la plus riche en détails, nette préférence pour le haut (les têtes).
- Sous-titres placés ailleurs que d'habitude (boîte sombre + lettres blanches, plus bas sur un plan produit…) : repérés seuls à 2 images/s, le cadre du plan descend pour les garder.
- Une seule compression (crf 17), son copié tel quel (-14 LUFS gardé). Environ 1 min d'analyse + 3 min de rendu par minute de vidéo (4 cœurs).
- TOUJOURS regarder ensuite ce qui est coupé, plan par plan (`--analyse-seule`, puis `controle_3x4.py coupe` et `controle_3x4.py plans`), et corriger à la main dans `corrections.json` :
  `{"35": 480, "120": [370, 100, 482.2, 482.75]}` = plan 35 cadré à 480 px du haut ; plan 120 qui glisse de 370 à 100 entre 482,2 et 482,75 s (enchaînement sans coupe : glisser pendant un moment SANS sous-titre, sinon il bouge à l'écran).
- À corriger à la main presque toujours : gros plans de visage (garder yeux + bouche, quitte à couper le front), visages tout en haut de l'image, écran de fin (offre, garantie, « Lien ci-dessous ») où tout ne tient pas en 3:4 (garder visage + offre, et couper au ras d'une pastille, jamais au milieu).
- Texte tout en bas coupé (ex. mention « Généré par IA ») : le remettre avec `--apres "drawtext=…:y=1398:enable='lt(t,1.6)'"`.
- `--format 4x5` : même chose en 1080x1350 (format conseillé pour les pubs dans le fil Meta ; 3:4 = grille Instagram, 90 px plus haut). Les numéros de plans et les corrections restent valables, mais revérifier les écrans de fin (90 px de moins).

## Sous-titres sur fond sombre (zéro flou visible) : `rendu_karaoke.py ... --fond-sombre vmake_zones.json`
Choix de l'élève (29/11/2026, FB1464) : un fond sombre arrondi derrière chaque sous-titre (opacité 0,8), assez grand pour couvrir AUSSI toute la zone de l'ancien sous-titre effacé, avec le karaoké par-dessus. Quand un ancien sous-titre reste sans sous-titre français, le sous-titre d'avant est prolongé (2 s au plus) pour garder le fond. C'est la seule façon sûre à 100 % de ne jamais voir le flou de l'effacement, sauf si on trouve une version de la pub sans sous-titres.

## Fond sombre sur une vidéo DÉJÀ FINIE, sans dossier de travail : `fond_sombre_fini.py`
Quand le dossier `travail/` a disparu et qu'il ne reste que la vidéo livrée (sous-titres français déjà incrustés, avec le flou de l'effacement autour) :
`python3 outils/rendu-1080/fond_sombre_fini.py finie.mp4 sortie.mp4 --origine comparaison.mp4 --origine-crop 540:960:0:0`
- Garde les mots de la vidéo tels quels (mêmes mots, même moment) : seuls leurs pixels blancs restent, l'ombre floue et le fond baveux passent sous un fond sombre arrondi (opacité 0,8, comme `rendu_karaoke.py --fond-sombre`).
- `--origine` : la pub d'origine (ici la moitié gauche d'une vidéo de comparaison, même nombre d'images) pour que le fond couvre aussi la zone de l'ancien sous-titre. Le fond s'arrête avec le sous-titre français (`--prolonge 0`, défaut).
- Cadence lue dans la vidéo (24 ou 30 images/s), jamais supposée : sinon l'image se décale du son (v10).
- `--combler 0.5` : entre deux phrases, si l'ancien sous-titre était encore là, le fond (vide) reste jusqu'à 0,5 s au lieu de clignoter. Pour les vidéos dont les anciens sous-titres ont été effacés par l'IA (MYBEET) ; pas sur un tableau à la craie (le fond vide cacherait le dessin, FB1464). Défaut : 0.
- Un sous-titre posé sur le produit de l'élève (étiquette rose, gélules bordeaux) est laissé sans fond, pour ne jamais cacher le produit.
- Écrit `sortie_zones.json` (sous-titres trouvés, images d'anciens sous-titres restées sans fond). Une seule compression (crf 18), son copié ; passer ensuite `outils/son/niveau.sh`.
- Pour vérifier avant d'envoyer : `--apercu 2,26,150 --dossier-apercu dir` (images avant | après, sans rendre la vidéo).
- **Sous-titre réécrit (v20, le plus propre)** : `--serre --fond-sur-produit --karaoke plan.json --redessine` (plan de `outils/sous-titres-karaoke/mots_par_police.py`). Fond plein (opacité 0,98) serré autour des mots, qui cache tout ce qui est dessous (ancien texte, étiquette du flacon, craie), et la phrase réécrite par-dessus avec la police de la vidéo (`--police`, `--taille`, 45 pour FB1464), lettres blanches à contour noir franc (`--contour 3`), mot dit en rose partout. Deux phrases mêlées par un fondu : la plus proche est écrite, le fond couvre les deux. Une phrase absente du plan garde l'ancien style. Contrôles avant d'envoyer : `python3 outils/rendu-1080/controle_texte_reecrit.py base.mp4 sortie.mp4` (texte écrit = texte de la base, image par image ; regarder chaque passage signalé : la main et la craie en donnent aussi) et `controle_sans_fond.py base.mp4 sortie.mp4` (sous-titre de la base resté sans fond ; la craie en donne aussi). Le plan doit venir d'une vidéo à fond serré sans karaoké (voir `outils/sous-titres-karaoke/LISEZMOI.md`).

## Couverture « produit + offre » (photo du produit de l'élève)
`python3 /home/user/mes-videos-amine-ia/outils/rendu-1080/couverture_produit.py photo.jpg couverture.jpg --format 9x16` (ou `4x5`).
Pour une image faite avec ChatGPT : vérifier avant qu'elle porte SA marque et SES vrais badges, sans texte inventé (« RICIE EN… »),
sans logo ni drapeau du concurrent, flacon entier (29/11/2026 : 2 essais refusés pour ces raisons, le 3e gardé).

## Écran de fin (`ecran_fin.py`)
Style choisi par l'élève le 29/11/2026 (MB1470) : photo de son produit avec zoom lent, offre en bandeau rose, garantie en blanc, « Lien ci-dessous » en jaune avec une flèche rose.
`python3 outils/rendu-1080/ecran_fin.py <photo_produit> travail/<REF>/ecran_fin.mp4 --offre "2 ACHETÉS + 1 OFFERT" --garantie "GARANTIE 90 JOURS"` (99 images = 3,3 s).
Le recoller sur les dernières secondes de la base (sans parole), avec un fondu de 10 images, et arrêter avant les bulles de fin de la fiche. Vérifier l'offre et la garantie sur la page produit.

## Repasser une vidéo FINIE en vraie HD : `repasser_en_hd.py`
Quand l'élève envoie la version HD (720x1280) d'une pub déjà livrée à partir de la petite source (360x640), sans tout refaire :
1. Couper la source HD pour qu'elle commence à la même image que la finie (comparer quelques images : MYBEET, 118 images coupées au début), sans perte (`-qp 0`).
2. IA de netteté sur cette source HD (`outils/ia-nettete/agrandir_rapide.py ... --int8`, environ 0,7 s par image, morceaux de 1000 images).
3. Karaoké (si voulu) : `python3 outils/sous-titres-karaoke/karaoke_fini.py finie.mp4 transcription_mots.json plan.json` (voir son LISEZMOI).
4. Assemblage, morceau par morceau dès que l'IA a fini un morceau :
```bash
python3 outils/rendu-1080/repasser_en_hd.py <morceau_ia.mp4> finie.mp4 segment.mp4 --debut-finie 0 --images 1000 --karaoke plan.json --crf 16 --muet
```
   puis les segments mis bout à bout (`-f concat -c copy`) avec le son (`--audio` ou celui de la finie).
- Partout où la finie diffère VRAIMENT de la HD (sous-titres, fonds sombres, textes refaits, produit, fin), on garde la finie ; ailleurs, l'image HD passée à l'IA. Ton de la finie ajusté sur la HD (la finie était 6 niveaux plus sombre).
- Petites taches ailleurs = écarts entre les deux IA : on garde la HD. Textes des bords (mention IA en haut, bas) : rectangle entier, sinon les lettres fines de l'ancien texte ressortent.
- `--karaoke` : mot dit en rose (216,27,96) ; fond sombre arrondi derrière les titres (« JOUR 14 »), qui suit leur fondu, lettres gardées dessus ; autour des titres, la zone du titre vient toujours de la finie (l'ancien titre de la HD ne revient jamais).
- `--plans-finie a-b` : plans pris en entier dans la finie (si un texte refait n'est pas tout repris).
- `--remplacer-finie dossier` : images de la finie corrigées (fNNNNN.png), prises à la place des images d'origine. Sert aux fondus où l'ancien texte se voit encore 1 à 4 images (cartes qui apparaissent, barre de recherche qui disparaît) :
  `python3 outils/rendu-1080/fondus_ancien_texte.py finie.mp4 dossier --carte 2567:2570:2566 --barre 2660-2663:2659:2665 --barre-y 900,1040` (voir l'aide en tête du fichier ; regarder `apercu.jpg`).
  Pour trouver ces images : planche finie | HD image par image sur les plans de cartes et d'écrans (l'ancien texte n'est visible qu'1/30 s).
  Sous-titre qui passe SUR le produit (le flacon grossit pendant un zoom de fin) : `sous_titre_sous_produit.py` l'efface (image voisine sans sous-titre, alignée image par image) et le réécrit sous le produit dans un fond sombre arrondi ; ses `mots.json` vont dans le plan karaoké (heures des mots : transcription Groq de la voix finale, gratuite) :
  `python3 outils/rendu-1080/sous_titre_sous_produit.py finie.mp4 dossier --images 9949-9987 --propre 9988 --zone 300,1288,780,1472 --lignes "si vous n'étiez|plus là." --haut 1400 --fiche fiche.json`
- Le mot dit en rose n'est coloré qu'à l'intérieur du fond sombre du sous-titre (lettres comprises) : une boîte de mot qui déborde sur une blouse blanche ou un stéthoscope ne le colore plus.
- `--apercu i,j --dossier-apercu dir` : images finie | sortie pour vérifier.
- Vitesse : environ 3 images/s (pendant que l'IA tourne). Part de la finie gardée : 4 à 8 % de l'image.

## Karaoké sur fond sombre à partir d'une liste de sous-titres : `karaoke_fond_sombre.py`
Quand on refait une vidéo déjà livrée (nouvelle source HD) sans son dossier de travail : les sous-titres datés en images viennent de l'ancienne fiche (ex. les patchs du bandeau blanc de la v01), le moment de chaque mot vient d'une transcription Groq de la voix finale.
```bash
python3 outils/effaceur/zones_effacees.py src_hd.mp4 clean.mp4 zones.json --bande 840 1020 --echelle 1.5
python3 outils/rendu-1080/karaoke_fond_sombre.py base_ia.mp4 cues.json mots.json sortie.mp4 --audio voix.m4a --zones zones.json [--debut A --fin B]
   [--inserer photos.mp4:14126:14126-14413,14526-14668] [--inserer postit.mp4:12000:12036-12050,12114-12126]
   [--remplacements remplacements.json] [--patches patchs.json --echelle-patches 3] [--positions 14126-14340:1800,14591-14668:1640]
```
- Style FB1464 v09 / MB1470 v11 : blanc, contour noir franc 4 px, ombre nette (2,3), mot dit en rose Betalia, fond noir arrondi à 80 % qui couvre aussi la zone de l'ancien sous-titre effacé.
- Mots alignés sur la voix (difflib) ; mots non retrouvés (chiffres dits en lettres…) : horloge par lettres entre leurs voisins.
- Une seule compression (crf 20), ou `--sans-perte` pour une étape intermédiaire. Écrit `<sortie>_cues.json` (sous-titres affichés).

## Revoir d'un coup les passages produit : `revue_passages.py`
Quelques passages d'une vidéo finie mis bout à bout, chacun en vitesse normale (avec le son) puis au ralenti x0,5, avec en haut « 1/3 · titre » et le minutage dans la vidéo. L'élève s'en sert pour dire ce qu'il faut améliorer (ex. tous les plans où son produit apparaît).
```bash
python3 outils/rendu-1080/revue_passages.py finie.mp4 revue.mp4 --passage "6630-6795:Le téléphone (page produit)" --passage "3:53.5-4:00.8:Flacon, gélules" [--sans-ralenti]
```
- Passage en images (« 6630-6795 ») ou en heures (« 3:41.0-3:46.5 »), puis « :titre ».
- Trouver les passages : planche d'images toutes les 2 s de toute la vidéo, puis planche serrée (une image sur 20) autour des plans repérés. Une recherche du rose de l'étiquette seule donne trop de faux (sweat rouge de l'enfant, cartes roses du téléphone).

## Enlever un passage d'une vidéo finie : `couper_passage.py`
```bash
python3 outils/rendu-1080/couper_passage.py finie.mp4 2666 2752 sortie.mp4   # images enlevées, de la 1re à la dernière comprises
```
- Seul le morceau entre les images clés autour de la coupe est réencodé (rien du tout quand on enlève un plan entier : les coupes de plan sont déjà des images clés), le reste est recopié tel quel.
- Son coupé aux mêmes instants, fondu enchaîné de 80 ms centré sur la coupe : pas de clic, son toujours calé sur l'image.
- Couper un plan ENTIER (de coupe à coupe) plutôt que l'heure exacte demandée : un bout de plan de moins d'1 s fait un flash. Le dire à l'élève.
- Pour la vidéo comparative, enlever les mêmes images du concurrent : `ffmpeg -i concurrent.mp4 -vf "select='not(between(n\,a\,b))',setpts=N/30/TB" -an -crf 14 concurrent_coupe.mp4`, puis `comparer.sh`.

## Vidéo des problèmes (contrôle d'une pub face aux règles de l'élève)
`python3 /home/user/mes-videos-amine-ia/outils/rendu-1080/video_problemes.py problemes.json <dossier>`
Fiche des règles (OK / NON) au début, puis chaque passage fautif avec la règle écrite en haut (son gardé). Format du JSON en tête du script. Pour montrer ce qui ne va pas AVANT de corriger.
