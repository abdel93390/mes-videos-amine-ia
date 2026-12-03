# Textes à l'écran refaits en français (sans Vmake, 0 crédit)

Polices : `bash /home/user/mes-videos-amine-ia/outils/polices/installer.sh` d'abord (Poppins Bold, Permanent Marker).

## Post-it écrit au feutre — `postit.py`
`python3 .../textes-ecran/postit.py <entree.mp4> <sortie.mp4> reglages.json`
Suit le post-it jaune image par image (même s'il bouge ou si la caméra zoome), refait le fond du papier, garde l'aimant et la main, et écrit le texte en Permanent Marker.
À lancer sur la base vidéo (`src.mp4`, en gardant `src_origine.mp4`), avant le rendu. Exemple de réglages dans le haut du script.
Post-it petit (texte de moins de 8 px) ou très penché : `"effacer_seul": true` (texte effacé, rien de réécrit), ou remplacer le plan par des images voisines.
Post-it tenu à la main (doigts posés dessus, il bouge) : `"effacer_seul": true, "encre": true` : seule l'encre est effacée, la main, l'aimant et le bord du papier restent intacts ; une zone par position du post-it (MYBEET, 03/12/2026).

## Badges jaunes arrondis — `badges_jaunes.py`
`python3 .../textes-ecran/badges_jaunes.py travail/<REF> badges.json [--echelle 3]` : repère chaque badge image par image (apparition animée comprise) et le réécrit (patchs dans la fiche).
Trouver les tranches de hauteur (`lignes_y`) sur une capture zoomée de la fin de la vidéo.

## Écran titre noir — `ecrans_titres.py`
`python3 .../textes-ecran/ecrans_titres.py travail/<REF> titres.json [--echelle 3]` : texte blanc sur fond noir (ex. « TRZY TYGODNIE PÓŹNIEJ » → « TROIS SEMAINES PLUS TARD »).
Passer les mêmes plages à `outils/bandeau-blanc/bandeau.py --sans …` : pas de bandeau sur un écran titre.

Ordre conseillé : post-it (base vidéo) → photos produit (`outils/photos-produit/`) → voix → bandeau → badges, écrans titres → rendu.

## Texte écrit sur un objet qui bouge (feuille, panneau, carton) : `texte_suivi.py`
`python3 /home/user/mes-videos-amine-ia/outils/textes-ecran/texte_suivi.py base_ia.mp4 8493 8550 fix/papier.mp4 --ref 8515 --ligne 222,1071,418,1027 --texte "TENSION ARTÉRIELLE"`
- Images du plan (première, dernière), image de référence où le texte est net, ligne de base du texte d'origine sur cette image (gauche, droite).
- Le texte français garde la hauteur, l'angle et la couleur de l'original, puis suit l'objet image par image (lumière et petit flou de bougé compris).
- Sortie à insérer dans la passe finale : `finir_karaoke.py ... --inserer fix/papier.mp4:fix/papier.json`. Regarder `fix/papier_controle.jpg`, surtout début et fin du plan.

## Écran de fin en pastilles (modèle de l'élève, 29/11/2026) : `ecran_fin_pastilles.py`
« 2 ACHETÉS + 1 OFFERT » blanc sur pastille rose de la marque (Inter Black resserré), « GARANTIE 90 JOURS » noir sur pastille blanche,
« Lien ci-dessous » noir sur pastille jaune + flèche rose vers le bas ; ombre douce sous chaque pastille. Plus lisible que du texte
posé sur l'image. Les textes d'origine sont effacés (remplissage) et les pastilles apparaissent au même rythme qu'eux.
Écrit pour MYBEET (positions en coordonnées 360 × S de montage_hd) : adapter les zones et le texte de l'offre (vérifiée sur la page produit).
Garder de la place sous la pastille jaune pour la flèche, et les sous-titres au-dessus (fiche : `rendu.sous_titres.positions`).

## Plan de fin = photo nette du produit de l'élève (`plan_fin_photo.py`, MYBEET 29/11/2026)
Quand le flacon du concurrent est trop petit ou flou pour une belle étiquette, l'élève préfère sa propre photo produit (faite avec
ChatGPT à partir de sa photo, vérifiée : sa marque, ses vrais badges, pas de texte inventé). Tout le dernier plan (8 s) : photo sur
fond flou, zoom lent de 6 %, CHAQUE image refaite depuis la photo d'origine (Lanczos) pour rester nette, pastilles de l'offre,
sous-titres plus bas (`rendu.sous_titres.positions`). Insérée en 1080 avec `finir_karaoke.py --inserer` (pas d'IA nécessaire).

## Titre en fondu de SORTIE (`titre_fondu_sortie.py`)
Quand le titre étranger revient pendant le fondu au noir APRÈS le titre français (MYBEET v03 : « DZIEŃ 14 » 0,3 s après « JOUR 14 ») :
`python3 outils/textes-ecran/titre_fondu_sortie.py finie.mp4 titres.json --apercu dossier` (regarder chaque image), puis `--plans dossier` ; recoller la zone du titre de ces images dans la vidéo finie et passer `outils/rendu-1080/remplacer_plan.py`. Exemple : `exemple_titres_sortie_MYBEET.json`. Besoin d'OpenCV : `pip install --user opencv-python-headless`.

## Textes qui suivent le fondu au noir de fin : `patchs_fondu.py`
Quand des patchs (pastilles, badges) suivis image par image se perdent pendant le fondu au noir final et que le texte d'origine revient :
```bash
python3 outils/textes-ecran/patchs_fondu.py patchs.json source.mp4 sortie.json            # montre la lumière des 120 dernières images
python3 outils/textes-ecran/patchs_fondu.py patchs.json source.mp4 sortie.json --debut 15044 --apres 14669
```
Le dernier patch de chaque texte avant `--debut` est reposé sur chaque image du fondu, assombri comme l'image.
