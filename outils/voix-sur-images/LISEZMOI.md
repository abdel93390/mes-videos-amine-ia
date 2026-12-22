# Voix posée sur les images (pubs courtes d'environ 30 s)
Méthode validée par l'élève le 22/12/2026 (5 pubs châle : « parfait, t'as fait du trop bon travail »).

## Étapes pour chaque pub
1. Source HD (720x1280). Dire la taille reçue.
2. Texte à l'écran : l'élève passe lui-même la vidéo sur le site Vmake ; lui donner l'original, reprendre sa sortie (`base.mp4`).
3. Transcrire la voix d'origine (Groq, gratuit, avec les moments). Séparer voix et fond si besoin de le garder.
4. Regarder les images : retirer tout ce qui montre la marque concurrente (carton, mention, nom), voix et image.
5. Script français : une phrase par phrase d'origine, **assez longue pour remplir son créneau** (début à début suivant,
   environ 20 caractères par seconde, mesuré le 22/12 sur 14 scripts : à 16, il reste 1 à 3 s de trou), plus une phrase dans les passages sans paroles. Ni trous, ni voix décalée.
   Pas de « Noël », pas de promesse inventée. L'élève valide le script, le nombre de caractères est annoncé.
6. `voix/lignes.json` : `[{"id":"S1","debut":0.0,"texte":"..."}]`, puis `python3 generer_voix.py <dossier>`.
7. `SANS_FOND=1 python3 finir.py <dossier> <base.mp4>` (voix seule : l'élève ne veut aucune musique sur ces pubs).
   Lire le rapport : « retard » près de 0, aucune phrase qui dépasse la vidéo.
8. `bash ../son/niveau.sh <dossier>/brut.mp4 <final>.mp4`
9. 3:4 : `python3 ../rendu-1080/version_3x4.py <final> <final_3x4> --bande 1440:1560 --sans-boites`
10. Comparatif : `bash ../rendu-1080/comparer.sh <sortie> "ORIGINAL (concurrent)" src.mp4 "NOTRE VERSION" <final>`
11. Contrôle : réécoute Groq, `silencedetect` (-45 dB, 0,7 s), planche d'images (sous-titres entiers, produit, marque).
12. Envoyer les vidéos et les comparatifs en une fois, fichier par fichier (pas de zip).

## Réglages
`AVANCE` (s d'avance permise sur le moment d'origine, 0,25), `GAP` (pause mini, 0,08), `TMAX` (accélération maxi,
1,15 ; 1,2 si le texte est chargé), `DUREE` (si la base est plus courte que `src.mp4`), `SUB_Y` (1500).
Phrases françaises trop longues : monter `AVANCE` (1,6) pour les enchaîner plus tôt, ou raccourcir le texte.
