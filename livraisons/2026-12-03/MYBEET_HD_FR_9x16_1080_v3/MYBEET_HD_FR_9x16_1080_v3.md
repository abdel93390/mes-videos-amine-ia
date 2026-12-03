# MYBEET 8 min 23 (l'escalier) — version française HD, v3 du 03/12/2026

Ce qui change par rapport à la v1 : tous les plans où l'on voit le flacon sont refaits avec le flacon **Betalia** et **animés**
(6:44 la main qui verse les gélules, 7:51 l'homme qui montre le flacon, 7:58 debout puis gros plan quand il verse,
8:04 la main qui pose le flacon, 8:06 les 3 flacons avec le badge « 2+1 OFFERTE »). Le reste de la vidéo est identique.

La vidéo finie fait 260 Mo : GitHub refuse les fichiers de plus de 100 Mo, elle est donc rangée ici en **4 parties qui se suivent** :

1. `MYBEET_HD_FR_9x16_1080_v3_partie1.mp4` : 0:00 à 2:06
2. `MYBEET_HD_FR_9x16_1080_v3_partie2.mp4` : 2:06 à 4:12
3. `MYBEET_HD_FR_9x16_1080_v3_partie3.mp4` : 4:12 à 6:21
4. `MYBEET_HD_FR_9x16_1080_v3_partie4.mp4` : 6:21 à 8:23 (les plans animés sont dans cette partie)

La vidéo entière, d'un seul morceau, et la comparaison avec le concurrent ont été envoyées dans la conversation du 03/12/2026.
Pour la recoller à partir des 4 parties (Amine peut le faire en quelques secondes, sans perte) :
`ffmpeg -f concat -safe 0 -i liste.txt -c copy MYBEET_HD_FR_9x16_1080_v3.mp4`, avec `liste.txt` qui contient les 4 lignes `file 'MYBEET_HD_FR_9x16_1080_v3_partieN.mp4'`.

- 1080x1920, image rendue plus nette par l'IA à partir de la source HD 720x1280
- sous-titres polonais effacés, sous-titres français karaoké sur fond sombre
- plans du flacon : images Kie (GPT Image 2) puis animation Kling 4.0 : 728,5 crédits Kie en tout
- `fiche.json` : réglages et bilan ; `controle.txt` : vérification seconde par seconde (+ contrôle des plans de la v3)
