# Effacer un nom ou un logo de marque sur une boîte (surface unie)

Pour une marque concurrente imprimée sur un carton (boîte tenue en main, couvercle) : la zone devient du carton uni, sans flou ni tache, le reste de la vidéo ne change pas (au pixel près).

1. Repérer les images où la marque se voit (image par image : sur une vidéo faite par IA, le texte change d'une image à l'autre).
2. Écrire un fichier de zones (modèle : `exemple_zones_video7_cozykind.py`) : pour chaque numéro d'image, des polygones serrés autour de ce qu'il faut enlever, sans toucher le texte gardé ni le bord de la boîte.
3. `bash effacer_marque.sh source.mp4 zones.py sortie.mp4` (sortie sans perte, son copié).
4. Contrôle : image avant | après à taille réelle, au début, au milieu et à la fin du passage ; contraste poussé pour voir les bords.

Seulement OpenCV, numpy, scipy (aucune IA, aucune licence à vérifier).
