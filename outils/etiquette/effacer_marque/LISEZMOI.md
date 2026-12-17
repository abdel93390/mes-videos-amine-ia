# Effacer un nom ou un logo de marque sur une boîte (surface unie)

Pour une marque concurrente imprimée sur un carton (boîte tenue en main, couvercle) : la zone devient du carton uni, sans flou ni tache, le reste de la vidéo ne change pas (au pixel près).

1. Repérer les images où la marque se voit (image par image : sur une vidéo faite par IA, le texte change d'une image à l'autre).
2. Écrire un fichier de zones (modèle : `exemple_zones_video7_cozykind.py`) : pour chaque numéro d'image, des polygones serrés autour de ce qu'il faut enlever, sans toucher le texte gardé ni le bord de la boîte.
3. `bash effacer_marque.sh source.mp4 zones.py sortie.mp4` (sortie sans perte, son copié).
4. Contrôle : image avant | après à taille réelle, au début, au milieu et à la fin du passage ; contraste poussé pour voir les bords.

Seulement OpenCV, numpy, scipy (aucune IA, aucune licence à vérifier).

## v2 : marque sur une carte ou un couvercle qui bouge (vidéo 31, pub Nonberry)
- Source en `yuv444p` : gardée en `yuv444p` (avant, tout passait en 4:2:0 et perdait un peu de couleur). Rien à régler : `effacer_marque.sh` lit le format de la source.
- Nouveaux types de zone, quand un polygone fixe ne suffit pas (la carte tourne, le couvercle bascule) : un masque par image, `(x0, y0, E, K)` avec `E` = pixels à effacer et `K` = pixels à garder (texte gardé, bords de la carte) ; le remplissage ne prend jamais un pixel gardé.
  - `'M'` : remplissage par le carton autour, comme `'P'`.
  - `'V'` : colonne par colonne (nom écrasé par le flou de mouvement).
  - `'L'` : ligne par ligne (carte dans l'ombre du couvercle).
- Modèle : `exemple_zones_video31_nonberry_cozykind.py` (masques rangés dans `exemple_zones_video31_nonberry_cozykind.npz`, même dossier).
- Contrôle en plus : le bord de la carte, image par image, jusqu'à la fin du plan. Sur la vidéo 31, le « d » final du nom dépassait au bord gauche de la carte de 7,4 à 8,1 s, vu seulement en regardant toute la fin du plan.
