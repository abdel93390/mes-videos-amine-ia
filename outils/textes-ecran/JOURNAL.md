# Journal des textes à l'écran

## v1 — 28/11/2026 (MYBEET → Betalia)
- Post-it « KARDIOLOG – ZADZWONIĆ » → « CARDIOLOGUE – APPELER » : frigo avec zoom (4591-4696), gros plan (12114-12124) : propre.
  Pièges corrigés : le jaune du papier (227,202,110) était pris pour de la peau → test de peau plus strict (rouge nettement plus fort que le vert) et petits pixels ignorés ;
  l'aimant rouge abîmé → protégé ; restes de lettres en haut → zone effacée = tout le post-it (enveloppe convexe), texte refait ensuite.
- Post-it tenu à la main (12051-12113, 6 px de texte, penché à 60°) : restes près du pouce → plan remplacé par l'aller-retour 12040-12050 avec le texte effacé (`effacer_seul`).
- Badges « 2+1 GRATIS / 90 DNI GWARANCJI / Link poniżej » → « 2+1 OFFERTE / GARANTIE 90 JOURS / Lien ci-dessous », jaune (251,212,12), Poppins Bold.
- Écrans noirs « TRZY TYGODNIE / SZEŚĆ TYGODNI / DWA MIESIĄCE PÓŹNIEJ » → « TROIS SEMAINES / SIX SEMAINES / DEUX MOIS PLUS TARD ».
- Outils rangés ici et testés depuis le dépôt (post-it sur un extrait de 3,6 s, badges et écrans titres sur MYBEET).

## 29/11/2026 — texte_suivi.py (MYBEET 1435027404874910, feuille du médecin à 4:40)
- « POMIAR CIŚNIENIA » sur la feuille tendue au patient, resté en polonais depuis la v01 (vu à la vérification plan par plan de la v03).
- 1er essai : points SIFT sur une boîte autour de la feuille → le décor immobile (pot à crayons, tensiomètre) l'emportait, le titre restait
  sur place quand la feuille bougeait. Corrigé : masque = la feuille seule (plus grande zone claire peu colorée).
- Fin du plan (feuille qui part vite, flou) : suivi aussi d'image en image + affinage ECC + choix de la meilleure ressemblance ; le flou
  de bougé ajouté ne doit faire que 0,4 fois le déplacement (avec 1 fois : texte en « code-barres »).
- Résultat : 58 images, 3 min, titre français à sa place sur tout le plan ; testé depuis le dépôt.

## 02/12/2026 — titre_fondu_sortie.py (MYBEET v03, fondu de SORTIE des titres)
- Vu en vérifiant la v03 : à la fin de JOUR 14 / 30 / 60, pendant le fondu au noir, « DZIEŃ 14 / 30 / 60 » revient (9 images, 0,3 s, à chaque titre : 7576-7584, 7787-7795, 8039-8047). `titre_fondu.py` ne refait que le fondu d'ENTRÉE.
- `titre_fondu_sortie.py` : même méthode côté fin (titre polonais effacé, titre français reposé au même niveau de lumière, 0,5 → 0,03).
- Piège : quand l'image s'assombrit, le seuil ne voit plus qu'une partie des lettres polonaises et des restes passaient sur les 2 dernières images. Corrigé : la forme du titre polonais vue sur la 1re image du fondu est effacée sur toutes les suivantes (le titre ne bouge pas).
- Test : `--apercu` sur les 3 titres, 27 images regardées une à une, plus aucune trace de DZIEŃ jusqu'au noir.

## 02/12/2026 — MYBEET 8 min 23 refait en HD (1080) : post-it du gros plan et carte de fin
- Post-it en 1080 : mêmes réglages que la v1 avec les zones x3. Gros plan : zone élargie jusqu'au bord droit (1080) — un trait de « ZADZWONIĆ » restait à 12124 ; et les 2 images où le post-it sort du cadre (12125-12126, flou de mouvement) passent en `effacer_seul` : le polonais flou s'y voyait aussi dans la v01.
- `patchs_fondu.py` (nouveau) : dans la v01, pendant le fondu au noir final (15044-15085), le suivi des pastilles rapetissait les patchs et « 2+1 GRATIS / 90 DNI GWARANCJI / Link poniżej » revenaient sur la dernière seconde. Le dernier patch de chaque texte est repris sur chaque image du fondu, couleurs multipliées par la lumière de l'image. Testé : pastilles françaises jusqu'au noir, plus aucune lettre polonaise.

## 03/12/2026 — postit.py après l'IA de netteté (MYBEET 8 min 23, frigo 4591-4696)
- Sur la base passée à l'IA de netteté, des pointillés de « KARDIOLOG – ZADZWONIĆ » restaient autour du texte français : le bord des lettres devient brun-rouge après l'IA et passait pour l'aimant rouge (protégé, donc pas effacé). Sur la même image agrandie en lanczos, c'était propre.
- Corrigé : l'aimant et la main ne sont plus que les GRANDES taches (aimant : au moins 0,2 % du post-it et 60 px ; main : 400 px), les petits bords rouges des lettres sont effacés. Testé sur le plan du frigo en 1080 (début, milieu, fin du zoom) : plus aucun reste, aimant intact.

## 03/12/2026 — postit.py : mode `"encre": true` pour le post-it tenu à la main (MYBEET 8 min 23, 12040-12113)
- Avant : le trou de 2 s pendant lequel le chef de chantier tient le post-it polonais était bouché par 11 images jouées à l'endroit puis à l'envers. L'élève refuse ces allers-retours (« des mouvements bizarres »). On garde donc le vrai geste et on efface seulement le texte du post-it (il est réécrit en gros juste après, sur le frigo).
- Le mode normal laissait « NIC » collé aux doigts : l'ombre orangée du papier sous les doigts passait pour l'aimant rouge, donc protégée.
- `"encre": true` (avec `effacer_seul`) : seule l'encre est repeinte avec le papier autour. L'encre, c'est ce qui est plus sombre que 90 % du papier (même floue quand le post-it bouge), pris dans le papier (trous du papier, doigts compris), bord élargi de 4 px pour le halo de l'IA. Ni la peau (claire et en grande tache), ni l'aimant (rouge vif), ni le décor ne sont touchés.
- Test : 4 images zoomées (post-it bas, en mouvement, à hauteur du torse, collé au pouce) puis une planche de tout le plan (1 image sur 5) : texte parti, main, aimant et bords du papier intacts ; il ne reste qu'une fine ombre le long du pouce, qui ressemble à l'ombre du doigt.
