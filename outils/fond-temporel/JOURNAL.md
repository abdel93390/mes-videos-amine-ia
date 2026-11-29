# Journal fond-temporel

## v1 — 27/11/2026 (FB1464, autre session) ; rangé ici le 28/11/2026
- Origine : branche `claude/magical-cori-nyon14`, `livraisons/2026-11-27/FB1464_FR_9x16_v04/fond_temporel.py` (dernière version) et `FB1464_FR_9x16_v02/realigner_vmake.py`.
- C'est fond_temporel.py qui a supprimé les « flous » que l'élève voyait bouger à chaque changement de sous-titre (version v03/v04 de FB1464).
- Vérifié ici : les scripts se compilent. Pas re-testés sur une vidéo (source FB1464 absente de cette session). Constantes FB1464 dans l'en-tête à adapter.

## v2 — 28/11/2026 (FB1464 v07, même session que la v1)
- Constat de l'élève sur la v05 : « des taches sur pratiquement toute la vidéo » (exemple : 0:05, traînée sombre à la place du sous-titre polonais).
- Cause : la v1 recopiait le fond des images voisines même quand il ne collait pas (ombre d'un sous-titre resté sur le modèle, dessin à la craie pas encore tracé, flacon qui bouge). Un premier contrôle de toutes les images de la v06 a aussi trouvé le bocal abîmé (2:24) et des taches noires sur l'étiquette (2:48), invisibles sur les 6 images de test.
- Corrections :
  - On part de l'image Vmake ; le vrai fond n'est accepté que par carrés de 8 px qui collent à Vmake (écart moyen < 10, écart max < 24) et au tableau attendu autour.
  - Modèles pris seulement sur un fond immobile (±3 images).
  - Filet anti-taches : un pixel nettement plus sombre que Vmake hors de la main est remis en Vmake.
  - Sous la main : Vmake tel quel.
  - Raccord de lumière calé sur la vraie image autour, avec des bords fondus.
  - Sous-titres repérés à leur ombre NOIRE (moyenne < 40), sinon la craie était prise pour du texte.
  - Fuite (sous-titre resté dans l'image Vmake) : vrai fond imposé.
- `refaire_plans.py` (nouveau) : refait seulement quelques plans (`a-b`) et les remplace dans clean_vmake.mp4. Sur FB1464, 2 169 images refaites en environ 25 min au lieu d'une heure.
- Contrôle de toutes les images après la v2 : passages signalés regardés un par un, tous propres. Restent de très légers points visibles seulement en zoom (0:05, 0:14), sous la main.
- Testé sur FB1464 (vidéo de 3 min 28, 720x1280) : livraison v07 du 28/11/2026, puis v08 avec l'IA de netteté.

## v3 — 28/11/2026 (FB1464 v08) : retouche.py et points.py
- En zoom, la v07 montrait encore, surtout près de la main (vers 0:14), de petits carrés plus clairs ou plus sombres et une tache. Ils venaient des carrés de 8 px de vrai fond, un peu décalés en lumière par rapport à Vmake. Il restait aussi quelques points sombres isolés (restes d'ombre).
- `retouche.py` : se fait APRÈS l'IA de netteté, sans la refaire (4 h sur FB1464). En 720, il calcule l'écart E = nettoyée − Vmake. Il en retire la partie lisse (σ 4) pour garder la texture fine du vrai tableau. Là où la lumière s'écarte de plus de 4 niveaux (σ 2,5), il reprend Vmake avec des bords fondus. Puis il bouche les points sombres (`points.py` : petits amas de 3 à 400 px, plus sombres de 22 que le tableau autour, hors main et objets colorés). La correction est agrandie ×1,5 et ajoutée à la base 1080. Jamais là où l'image Vmake contient encore un sous-titre (fuite).
- Test sur 8 images (0:05, 0:13-0:14, 1:01, 2:20, 3:10-3:11) : carrés et tache partis, traits de craie et texture gardés, « więcej » toujours effacé.

## 29/11/2026 — reference_1080.py + points_1080.py (FB1464 v08)
- Après l'IA de netteté, il restait des points et traits sombres fins (contours des anciennes lettres) dans la bande, par ex. à 0:05. points_1080.py les repère en « chapeau noir » (fermeture 7x7, seuil 7), hors dessins à la craie, et les bouche.
- Haut du bocal « effacé » à 2:24 (déjà dans la v07) : l'image Vmake était floue sous le sous-titre. Le vrai dessin, visible quelques images plus loin, était refusé, car le contrôle se faisait contre Vmake. Désormais le contrôle se fait entre images, loin de la bave de l'effaceur, par bandes recalées. 3436-3459 est forcé (bave sur tout le dessin).
