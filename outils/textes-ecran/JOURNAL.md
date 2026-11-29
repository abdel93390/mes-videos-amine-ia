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
