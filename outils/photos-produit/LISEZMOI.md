# Photos du produit de l'élève à la place du produit concurrent

1. Récupérer sa fiche et ses photos (boutique Shopify) :
   `python3 /home/user/mes-videos-amine-ia/outils/photos-produit/recuperer.py <lien du produit> travail/<REF>/produit`
   Lire la description : composition, dosage, procédé, offre, garantie. Lister les écarts avec la pub d'origine et **demander à l'élève** avant de changer un argument (MES-REGLES.md).
2. Repérer les plans du produit concurrent sur une planche détaillée (une image toutes les 16 images de la fin de la vidéo) : début et fin de chaque plan, flacon visible même à moitié.
3. Écrire `reglages.json` (exemple en haut de `inserer.py`) et lancer sur la base 1080 :
   `python3 .../photos-produit/inserer.py <base 1080>.mp4 <sortie>.mp4 reglages.json --inserts travail/<REF>/inserts.json`
4. Plans où le flacon passe dans la main (verser des gélules…) : plutôt garder les images voisines sans flacon (`rendu.remplacements`, mode `aller_retour`).
Regarder un aperçu des recadrages avant toute la vidéo (bords coupés, texte de la photo coupé, badge qui cache l'étiquette).

## Petit flacon concurrent qui reste dans un plan (posé sur une table, posé par une main)
Quand remplacer tout le plan par une photo casserait la scène (le personnage parle encore), remplacer seulement le corps du flacon par celui du flacon de l'élève, suivi image par image :
`~/.cache/effaceur/env/bin/python /home/user/mes-videos-amine-ia/outils/photos-produit/etiquette_flacon.py <base 1080>.mp4 <sortie>.mp4 reglages.json --essai <1re>,<milieu>,<dernière> --apercu travail/<REF>/essai_flacon`
Regarder les aperçus (avant | après), puis relancer sans `--essai`. Le faire sur `src.mp4` ET `clean_vmake.mp4` de la base 1080. Mode d'emploi et pièges en haut du script.

## Garder le flacon dans la main, avec l'étiquette de l'élève (`etiquette_en_main.py`) — 29/11/2026
Mieux que remplacer le plan par une photo : l'étiquette concurrente est suivie image par image (OpenCV, points SIFT) et remplacée par celle de la photo du produit, **fondue** dans le flacon : elle prend la forme exacte de l'ancienne étiquette (plus de coin qui dépasse), sa lumière, sa couleur et son flou, suit la courbure du flacon, et les doigts restent devant.
(`etiquette_flacon.py` est un autre outil : petit flacon posé sur une table, MB1470.)
1. Installer OpenCV dans l'environnement de l'IA : `~/.cache/sr/env/bin/pip install opencv-python-headless scipy`.
2. Repérer, sur une grille, le rectangle de l'étiquette d'origine sur une image nette du plan (`--ref`) et celui de l'étiquette sur la photo du produit (haut de l'étiquette → bas du panneau blanc).
3. **Fabriquer d'abord une étiquette propre** (`fabriquer_etiquette.py`, 29/11/2026) : dérouler l'étiquette de la photo, mesurer chaque élément sur la grille, écrire le plan (exemple : `exemple_betalia.json`, « source » = l'image déroulée), la dessiner à plat (lettres en vraie police, fond uni, cercles décoratifs, logos repris de la photo et lissés) puis l'enrouler comme sur un flacon. C'est ce qui donne une étiquette nette « bien fabriquée » comme celle du concurrent ; un morceau de photo collé reste flou.
4. Lancer `etiquette_en_main.py` (mode d'emploi en haut du script) plan par plan, sur la base 1080, avec l'étiquette fabriquée : `--photo etiquette_enroulee.png --coins-photo 0,0,<largeur>,<hauteur> --propre` (images d'origine en petite définition : `--source src_origine.mp4 --ia`). Ne PAS ajouter `--meme-ia` avec une étiquette fabriquée : l'élève trouve le résultat flou (« sa photo, il n'y a aucun flou de A à Z »).
5. Vérifier avec `--controle dossier` (masques) et une planche avant / après en gros plan, surtout la fin des plans (flacon qui recule ou tourne) : bords, doigts, restes de l'ancienne étiquette.
Marche bien quand l'étiquette est assez grande et que les deux étiquettes ont la même disposition (rose en haut, panneau blanc en bas). Plans difficiles (plusieurs flacons, très petit, versement) : à essayer plan par plan, sinon garder la photo.

## Plans animés (Higgsfield / Kling) — 29/11/2026
- `inserer_clips.py entree.mp4 sortie.mp4 "clip.mp4:a-b;clip2.mp4:c-d:K;..."` : remplace plusieurs plans par des clips animés en un seul passage (mise en 1080x1920 à 30 i/s). `K` : ne garder que les K premières images (avant un défaut), puis aller-retour.
- `coller_etiquette.py entree.mp4 sortie.mp4 nb fps x0 y0 x1 y1 [image_nette.png]` (ou `POLY="x,y;x,y;..."` pour une zone penchée) : recolle sur toutes les images l'étiquette nette de l'image d'origine, suivie par ECC affine. Pour un pot qui bouge peu ; si la corrélation tombe sous 0,9 ou si l'étiquette se dédouble sur la planche : ne pas l'utiliser.
- `verif_zone.py planche.jpg clip.mp4 nb x0 y0 x1 y1` : planche de contrôle (une image sur 3, recadrée sur le pot).
- Produit POSÉ et IMMOBILE dans un plan court presque fixe : pas d'IA vidéo. Une image GPT Image 2 (10 crédits), puis le produit net collé sur le vrai plan (suivi ECC, fondus, couleurs) : `exemples/MYBEET_HD/cuisine_355/` et JOURNAL du 03/12/2026.
- Produit TENU EN MAIN (qui bouge avec la main) : une image GPT Image 2 du plan (10 crédits), puis `pot_en_main.py` colle le pot net sur toute la vidéo : suivi de l'étiquette image par image, doigts de la vidéo gardés devant, couleurs calées sur l'ancien pot. Commande, réglages et pièges : JOURNAL du 03/12/2026 (MB1470, 3 plans). Badge rond mal écrit par GPT (« Végant ») : `corriger_badge.py` (vrai badge de la photo).
- Plan d'une vidéo FINIE refait par Kie (images GPT Image 2 validées par l'élève, puis Kling 4.0 `keyframe-to-video` : vraie 1re image, image clé, dernière image) : textes de la finie remis en calques, sans les redessiner. Exemple complet et coûts : `exemples/MYBEET_HD/fin_kling/` et JOURNAL du 03/12/2026.

## Refaire toute l'étiquette d'un pot vu de face dans une vidéo FINIE — `reetiqueter_pot.py` (01/12/2026, FB1464)
Pour un pot posé (immobile dans chaque plan) ou qui entre en glissant, quand la source propre n'existe plus :
1. Étiquette propre aux proportions du pot (hauteur / largeur vue de face, ici 1,405) : plan `exemples/FB1464/plan_etiquette.json`
   (= exemple_betalia.json étiré en hauteur SANS déformer les lettres : seules les positions descendent ; icônes : « vers »), puis
   `fabriquer_etiquette.py dessiner` et `enrouler`.
2. `plans.json` (exemple `exemples/FB1464/plans.json`) : plans fixes, entrée « glisse », fondus enchaînés, sous-titres à redessiner sur le pot.
3. `python3 reetiqueter_pot.py entree.mp4 sortie.mp4 plans.json etiquette_enroulee.png --apercu dossier` (début / milieu / fin, avant | après), puis sans `--apercu`.
Main et craie : écart avec le pot « propre » (médiane du plan). Sous-titres sur le pot : redessinés avec rendu.py (mêmes réglages que la fiche).


## Boîte du concurrent refaite par IA (Kie GPT Image 2) puis montée sur les plans
Pour les plans où le personnage montre ou pose la boîte du concurrent (testé sur MYBEET HD, 03/12/2026 : 8 images, étiquettes toutes justes).
1. Une image propre par moment du plan (base nettoyée, sans sous-titres), en jpg qualité 95, plus la photo du flacon de l'élève
   recadrée sur le flacon seul. Les pousser sur la branche de la session (pas sur main) pour avoir une adresse publique :
   `https://cdn.jsdelivr.net/gh/abdel93390/mes-videos-amine-ia@<sha>/<chemin>` (ou raw.githubusercontent.com si jsDelivr refuse).
2. `taches.json` : `[{"nom": "kie_14170", "images": [<plan>, <flacon>], "consigne": "..."}]` puis
   `python3 kie_remplacer.py taches.json sorties` (10 crédits l'image, environ 2 min pour 8 images lancées ensemble).
   Accord de l'élève AVANT, coût annoncé. Consigne qui marche : « Recreate image 1 exactly (même personnage, pose, main, décor,
   cadrage, lumière, style 3D). Replace ONLY the MyBeet bottle with the Betalia bottle of image 2 (même taille, position, angle).
   Copy the label exactly from image 2 » + la liste des textes de l'étiquette + « No subtitles, text overlays, stickers or badges ».
3. Montage : `python3 images_ia_sur_plans.py entree.mp4 sortie.mp4 montage.json` : chaque image tenue sur sa partie du plan
   avec un zoom lent vers le produit, fondu de 8 images entre deux images d'un même plan (plan qui avance vers le produit puis
   recule), badge « 2+1 OFFERTE » possible. Sortie sans perte, à recoller dans le rendu comme les autres plans insérés.
4. Avant de refaire la vidéo livrée : planche avant | après + gros plans des étiquettes + court aperçu côte à côte envoyés à l'élève.

### Animer ces images (l'élève ne veut pas d'images fixes avec zoom)
1. `kie_taches.py taches.json sorties` : Kling 4.0 « keyframe-to-video » sur Kie (`"model": "kling-4.0/keyframe-to-video"`),
   avec les images Kie validées comme première image, images clés et dernière image (`first_frame_url`, `keyframe_urls`,
   `last_frame_url`, cités dans la consigne par @first_frame, @keyframe_1…, @last_frame). 720p suffit (l'IA de netteté passe
   après) : 28,5 crédits/s (85,5 pour 3 s, 171 pour 6 s) ; 1080p : 42,5/s. Durée 3 à 30 s. Accord de l'élève AVANT, coût annoncé.
   Consigne : « Continuous single shot, no cut », le mouvement voulu entre les images, et le texte exact de l'étiquette
   (« stays exactly as in the frames, sharp, readable and unchanged »). Sortie 24 i/s au format de la première image.
2. `retemps.py k.mp4 k_N.mp4 <N> --taille 720x1280` : le plan IA étalé ou resserré sur les N images du plan (30 i/s) par flux
   optique, sans doublon. Plan très court (moins de 1,5 s) : couper d'abord la partie utile du plan IA (vitesse naturelle).
3. IA de netteté (`outils/ia-nettete/agrandir_rapide.py --taille 1080x1920 --sans-perte`), puis recoller à la place des images fixes.
4. Raccords : quand le plan commence ou finit sans le produit (main vide, paume avec les gélules, table vide), donner la VRAIE image
   de la vidéo comme `first_frame_url` / `last_frame_url` et l'image Kie en `keyframe_urls` : aucun saut avec les plans voisins.
   Plan de 0,8 à 1,6 s : 3 s générées (le minimum) puis resserrées par `retemps.py` (le geste d'origine est rapide, ça reste naturel).
5. Petit texte d'étiquette faux sur l'image Kie (pastille « Complément alimentaire ») : le réécrire à la main avant de lancer Kling
   (`exemples/MYBEET_HD/corriger_pastille.py`), sinon la faute passe dans toute la vidéo.
