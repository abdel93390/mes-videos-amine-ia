# Fond temporel : effacer les sous-titres avec le vrai fond des images voisines (fond fixe)

Écrit pour FB1464 (tableau noir, 720x1280) par une autre session le 27/11/2026, rangé ici le 28/11/2026.

## fond_temporel.py
Dans la bande des sous-titres, chaque pixel caché par le texte prend la valeur du même pixel dans l'image la plus proche du même plan (±240 images) où il n'est ni sous un sous-titre ni sous la main ; sinon la valeur Vmake (ou effaceur). Sur un fond fixe (tableau, mur), c'est le vrai fond : plus de « flous » qui bougent à chaque changement de sous-titre. Un fond fixe peut s'en passer de Vmake (0 crédit).
Usage : `python3 .../fond-temporel/fond_temporel.py src.mp4 clean_vmake.mp4 vmake_zones.json sortie.mp4`
**À adapter en haut du script** : `W, H` (taille), `Y0, Y1` (bande des sous-titres), `COUPES` (débuts de plans : `analyse.json` → `plans`), `FLACON` (plage et colonnes où un objet traverse la bande : on y garde Vmake). Les sous-titres sont repérés à leur ombre décalée de 3 px (`sous_titres()`).
Version 2 (28/11/2026) : part de Vmake et n'accepte le vrai fond que par carrés de 8 px qui collent ; un filet anti-taches remet Vmake sur toute tache sombre (voir JOURNAL).
Avant de livrer : contrôler TOUTES les images de la bande, pas seulement quelques captures. Chercher les taches sombres (pixel plus sombre que Vmake de plus de 22, hors main) et les restes de sous-titre (`sous_titres()`), puis regarder un par un les passages signalés.

## refaire_plans.py
Refait seulement quelques plans après une correction, au lieu de toute la vidéo : `python3 .../fond-temporel/refaire_plans.py 63-650 3389-3551` (dans le dossier de travail, avec src.mp4, clean_vmake_v2.mp4 = Vmake d'origine, vmake_zones.json et clean_vmake.mp4).

## realigner_vmake.py
Vmake rend parfois une vidéo qui a perdu des images en cours de route (FB1464 : 20 images perdues réparties dans toute la vidéo). Ce script recale la sortie Vmake image par image sur la source.
Usage : `python3 .../fond-temporel/realigner_vmake.py src.mp4 vmake_original.mp4 clean_vmake.mp4`, puis `python3 amine/scripts/vmake.py travail/<REF> --existant`.

## retouche.py (après l'IA de netteté)
Enlève les petits carrés de lumière et les points sombres que fond_temporel peut laisser (surtout près de la main), directement sur la base 1080 déjà agrandie, sans refaire l'IA :
`python3 .../fond-temporel/retouche.py clean_vmake.mp4 clean_vmake_v2.mp4 src.mp4 vmake_zones.json <base_1080.mp4> <base_1080_retouche.mp4>` (dans le dossier de travail 720 ; clean_vmake = sortie de fond_temporel, clean_vmake_v2 = Vmake d'origine). Environ 15 min pour 3 min 30.

## reference_1080.py (+ points_1080.py) : dernière finition de la bande des sous-titres, sur la base 1080
`python3 outils/fond-temporel/reference_1080.py <base_1080.mp4> <vmake_zones.json> <sortie.mp4> --config reglages.json` (exemple : `exemple_finitions_FB1464.json`)
- Sous un ancien sous-titre, reprend le vrai dessin d'une autre image du même plan où cet endroit est visible. Le travail se fait par bandes de 48 px, recalées, car la caméra peut zoomer lentement. L'image n'est acceptée que si le tableau autour est identique.
- Puis bouche les restes sombres des contours des lettres, que l'IA de netteté rend plus visibles. Les zones de dessins à la craie ne sont jamais touchées.
- `forcer` : pour un endroit où l'effaceur a bavé sur tout le dessin (le contrôle est alors impossible), on donne à la main les images de référence. À vérifier à l'œil sur la source.
- Environ 0,4 s par image.
