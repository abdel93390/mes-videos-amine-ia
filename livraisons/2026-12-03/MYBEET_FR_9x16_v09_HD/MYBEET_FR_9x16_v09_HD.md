# MYBEET 5 min 30 (Richard et Michel) — version française HD v09, 03/12/2026

Dernière version : la v08 sans le gros plan du téléphone dans la voiture (1:29 à 1:31, demandé par l'élève).

La vidéo finie fait 286 Mo : GitHub refuse les fichiers de plus de 100 Mo, elle est donc rangée ici en **4 parties qui se suivent** :

1. `MYBEET_FR_9x16_v09_HD_partie1.mp4` : 0:00 à 1:29
2. `MYBEET_FR_9x16_v09_HD_partie2.mp4` : 1:29 à 2:56
3. `MYBEET_FR_9x16_v09_HD_partie3.mp4` : 2:56 à 4:26
4. `MYBEET_FR_9x16_v09_HD_partie4.mp4` : 4:26 à 5:30

La vidéo entière, d'un seul morceau, a été envoyée dans la conversation du 03/12/2026.
Pour la recoller à partir des 4 parties (Amine peut le faire en quelques secondes, sans perte) :
`ffmpeg -f concat -safe 0 -i liste.txt -c copy MYBEET_FR_9x16_v09_HD.mp4`, avec `liste.txt` qui contient les 4 lignes `file 'MYBEET_FR_9x16_v09_HD_partieN.mp4'`.

- 1080x1920, image rendue plus nette par l'IA à partir de la source HD 720x1280
- sous-titres polonais effacés, sous-titres français karaoké sur fond sombre
- voix françaises des personnages (ElevenLabs, v02), son à -14 LUFS
- produit Betalia : page produit sur le téléphone, flacon collé sur le plan cuisine, plan de fin refait par IA
- `fiche.json` : réglages et bilan ; `controle.txt` : vérifications
