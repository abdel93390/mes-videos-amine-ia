# Journal — lèvres IA

## 29/11/2026 — MB1470 (Betalia), plan de la maman (5 s, profil) puis papi
- LatentSync (démo gratuite) : maman OK en 38 s ; papi refusé, quota gratuit épuisé (un plan par jour).
- MuseTalk 1.5 installé sur la machine (CPU 4 cœurs) : maman 150 images en 7 min 46. Visage YuNet trouvé sur 150/150 (maman) et 195/195 (papi).
- Les deux faits sur l'image 360 puis IA de netteté : bouche aussi nette que le visage. Comparaison à 3 (v08 / MuseTalk / LatentSync) envoyée à l'élève.

## 29/11/2026 — MB1470 v09 : toute la vidéo (32 passages, 3096 images)
- `--lot travaux.json` : le modèle est chargé une seule fois pour tous les passages ; `--bf16` : 2 fois plus rapide (écart 0,7/255, invisible).
- Durée réelle : 1 h 48 pour 3096 images (environ 2,1 s par image) sur 4 cœurs. Le délai max d'une tâche de fond est 2 h : au-delà, couper la liste en deux lots.
- Chaque passage reçoit seulement la voix française de la personne qu'on voit (sinon la bouche bouge sur la voix de l'autre).
- Recollage dans la base 1080 : seule la zone où MuseTalk change l'image (bas du visage), bord adouci, fondu de 4 images en début et fin de passage.
- Contrôle (verifier_levres.py) : 2 passages sur 32 faux (papi devant la cheminée) : YuNet voyait un 2e « visage » dans le feu, plus grand que le vrai, et le lissage du cadrage mélangeait les deux → motif du pull abîmé. Corrigé : visage au meilleur score. Refaits : 0 image loin de la bouche.
- Barbe lissée par MuseTalk autour de la bouche : recollage avec remise du grain d'origine là où la forme ne change pas (recoller_levres.py). Testé sur L20 (papi, barbe) : poils de barbe revenus, lèvres MuseTalk gardées.
