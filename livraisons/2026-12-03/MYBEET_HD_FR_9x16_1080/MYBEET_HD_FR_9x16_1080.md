# MYBEET 8 min 23 (l'escalier) — version française HD, 03/12/2026

La vidéo finie fait 267 Mo : GitHub refuse les fichiers de plus de 100 Mo, elle est donc rangée ici en **4 parties qui se suivent** :

1. `MYBEET_HD_FR_9x16_1080_partie1.mp4` : 0:00 à 2:06
2. `MYBEET_HD_FR_9x16_1080_partie2.mp4` : 2:06 à 4:16
3. `MYBEET_HD_FR_9x16_1080_partie3.mp4` : 4:16 à 6:21
4. `MYBEET_HD_FR_9x16_1080_partie4.mp4` : 6:21 à 8:23

La vidéo entière, d'un seul morceau, a été envoyée dans la conversation du 03/12/2026.
Pour la recoller à partir des 4 parties (Amine peut le faire en quelques secondes, sans perte) :
`ffmpeg -f concat -safe 0 -i liste.txt -c copy MYBEET_HD_FR_9x16_1080.mp4`, avec `liste.txt` qui contient les 4 lignes `file 'MYBEET_HD_FR_9x16_1080_partieN.mp4'`.

- 1080x1920, image rendue plus nette par l'IA à partir de la source HD 720x1280
- sous-titres polonais effacés, sous-titres français karaoké sur fond sombre
- voix française de la première version (aucun crédit dépensé)
- `fiche.json` : réglages et bilan ; `controle.txt` : vérification seconde par seconde
