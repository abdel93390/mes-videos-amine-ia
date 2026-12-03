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

## 02/12/2026 — MB1470 refait depuis l'original HD (720x1280), extrait 0-34,6 s
- MuseTalk lancé directement sur la base 720 effacée (visage d'environ 250 px, proche des 256 px du modèle) : pas besoin de passer par 360.
- Défaut vu sur la fillette (L01) : sur les images où elle est de profil, YuNet ne la trouve pas et prenait la maman, en haut de l'image (score 0,59) ; le lissage mélangeait les deux cadrages et la bouche de la maman bougeait sur la voix de la fillette.
  Corrigé : un seul visage suivi sur tout le passage (le plus proche du précédent ; départ = 4e élément [x, y] du lot, sinon le plus sûr).
- Garçon qui se retourne (L07, de dos à la fin) : quand le visage est perdu plus de 5 images, l'image d'origine est gardée (fondu de 4 images), au lieu de coller une bouche sur l'arrière de la tête.
- Sortie MuseTalk maintenant sans perte (qp 0) : l'ancien crf 10 laissait un bruit de ±6 sur toute l'image, gênant pour repérer la zone changée au recollage.

## 02/12/2026 — MYBEET HD (5 min 33, 6 personnages) : essai sur 26-37 s, liste des passages corrigée avant la vidéo entière
- Essai regardé avant envoi : entre 32 et 36 s, le plan passait de la femme au papi puis revenait au papi, sans être vu comme 3 plans (écart d'image 24,6 et 24,1, seuil 25). Un seul passage « FEMME » : la bouche du papi bougeait sur la voix de la femme.
- Recherche dans toute la vidéo : 10 coupes manquées (écart 12 à 25, au moins 4 fois l'écart des images voisines) et 7 fondus au noir pris dans un seul plan. 13 passages avaient été oubliés, parce que l'image du milieu du plan (celle regardée pour savoir qui parle) était noire.
- Nouvel outil `controle_passages.py` : suit le visage image par image comme MuseTalk et signale coupe, fondu, visage perdu, saut d'une personne à l'autre ; planches 1re / milieu / dernière image de chaque passage. Liste corrigée : 90 passages, 6 872 images, « 0 à voir » (une coupe du même papi au même endroit, coupée quand même en deux).
- Première version de l'outil : elle gardait en mémoire toutes les images des passages (5,4 Go) et a été arrêtée par manque de mémoire, pendant que l'IA de netteté et MuseTalk tournaient (heureusement intacts). Maintenant, seules les miniatures sont gardées.
- `recoller_meme_taille.py`, `recoller_levres.py`, `verifier_levres.py` acceptent maintenant le 4e élément `[x, y]` du lot (ils s'arrêtaient sur « too many values to unpack »).
- Vitesse : MuseTalk à environ 9 s par image quand l'IA de netteté tourne en même temps (2,1 s seul). Lancer la vidéo entière seul.

## 03/12/2026 — `ia_bouche_seule.py` : l'IA de netteté sur la bouche seule (MYBEET, lèvres sur toute la vidéo)
- Vidéo entière : 90 passages, 6 872 images. MuseTalk seul : 2,1 à 2,8 s par image (environ 5 h en tout), coupé 2 fois (limite de 2 h des tâches de fond, puis un redémarrage de la machine) : chaque passage fini est gardé, la reprise refait seulement les passages manquants.
- L'élève : « découpe et accélère ». Au lieu de repasser les 6 872 images entières dans l'IA de netteté (environ 1 h), seule la zone changée par MuseTalk est repassée dans le même modèle int8 (entrée de taille libre), avec 24 px de contexte, calée sur des nombres pairs (x1,5 juste), puis collée sur la base IA déjà faite (masque élargi de 4 px, adouci).
- Essai sur les 322 images de l'essai lèvres : 64 s pendant que MuseTalk tournait, 6 % de l'image repassée, écart moyen 1,8 niveau avec l'IA sur l'image entière dans la zone (côte à côte : pareil à l'œil), aucun écart ailleurs (± 1 de conversion).
- Composition des 10 segments : 2 en même temps (le compositeur utilise environ 2 cœurs sur 4).
- `verifier_levres.py` : 1 passage « À REFAIRE » sur 90 (548-656, la femme de profil à droite, le papi de face à gauche) : fausse alerte, le contrôle prenait le visage le plus sûr (le papi) alors que MuseTalk travaillait sur la femme (bouche refaite proprement, regardée à 1:1). Le contrôle suit maintenant la personne du lot (`[x, y]`, puis le visage le plus proche d'une image à l'autre) : « ok, 0 loin de la bouche, écart 0,30 ».

## 03/12/2026 — MYBEET v06 : vidéo entière avec les lèvres, contrôle final
- Remontage : 10 segments de 1000 images, 2 en même temps, environ 5 min par paire (10:15 → 10:44), assemblage + son -14 LUFS : 9 992 images, 290 Mo.
- Contrôle (`comparer_bouches.py`, 8 min) : hors passages, seulement du bruit de compression (aire changée 2 100 px au plus, sans forme) ; dans les passages, 90 planches regardées : bouches naturelles et nettes, papi, femme, docteur, Michel, petit-fils, câlin.
- 1 défaut : fin de « Je vais t'apprendre » (passage 89, 9151-9159), dans le fondu au noir de la fin : tache sombre au coin droit de la bouche sur 9155-9158. Corrigé avec `--levres-retour 9151-9156` (bouche refaite en fondu vers celle d'origine, puis origine) : tache partie, luminosité du fondu identique à la v05 (à 0,1 niveau près).
- Piège : la 1re relance a planté (variable `w` réutilisée dans l'ajout, alors qu'elle sert au masque) et le script a quand même assemblé le segment coupé (149 images au lieu de 992) : vidéo trop courte. Toujours contrôler le nombre d'images d'un segment avant de l'assembler.
- Petit-fils (passages 77 et 88) : sa dent manquante n'apparaît plus quand la bouche est refaite (MuseTalk dessine une rangée de dents pleine). À signaler à l'élève.
- Verdict de l'élève sur la v06 : « tout ça pour ça » ; la bouche est floue quand il parle. Vérifié à 1:1 (image 3444, Richard) : dents et lèvres nettement plus molles que la v05 (netteté 8 contre 14). Le modèle redessine la bouche en 256 px puis l'agrandit : même avec l'IA de netteté sur la zone, elle reste plus douce que le reste de l'image HD. Le contrôle (planches réduites à 200 px) ne le montrait pas : regarder les bouches à 1:1 pendant qu'ils parlent, dents visibles. L'élève garde la v05.
