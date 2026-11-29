# Journal craie-tableau

## v1 — 27/11/2026 (FB1464, autre session) ; rangé ici le 28/11/2026
- Origine : branche `claude/magical-cori-nyon14`, `livraisons/2026-11-27/FB1464_FR_9x16_v02/` (craie_flacon.py + craie_flacon.json), resté hors de `main` et hors de `outils/`.
- La police utilisée (Architects Daughter, .woff) était dans le dossier temporaire de cette session : perdue. Remplacée par le .ttf officiel de Google Fonts (même police, licence OFL) dans `outils/polices/`, chemin corrigé dans `exemple_FB1464.json`.
- Vérifié ici : le script se compile. Pas re-testé sur une vidéo (source FB1464 absente de cette session).

## 28/11/2026 — craie_ajout.py (FB1464 v08)
- Demande de l'élève : écrire l'offre et le nom de la marque à la craie au moment où la voix les dit. « BETALIA » au-dessus du flacon (2:44, images 3951-4084) ; « 2 ACHETÉES » et « LA 3ÈME OFFERTE ! » en haut de la dernière scène (3:11, images 4588-4841), au-dessus de « UNE RÉCOLTE PAR AN ».
- Testé sur deux extraits en 720 : écriture au rythme de la voix, passe derrière la main, ne touche aucun dessin. « 2 ACHETÉES = 1 OFFERTE » écarté, car le « 1 » de la police se lisait « I ».

## 29/11/2026 — craie_1080.py (FB1464 v08)
- Contrôle mot par mot de la v08 (fin de chaque plan, source à côté) : défauts présents depuis la v01 et pas vus avant. « NITRATE: » et « NITRIQUI » (dernière lettre jamais écrite : la progression plafonnait sous 100 %). « QUEL…QUES HEURES » barré avec des restes de « KILKA GODZIN » (les pixels le long des barres étaient remis tels quels, lettres comprises). Une tache noire sur « HEURES ». Le « 1 » de « 1 KG = 1 PORTION » se lisait « I ». Des trous noirs dans la main près du bâton de craie.
- craie_1080.py refait tous les mots directement en 1080, après l'IA. Une barre est gardée seulement si c'est un trait continu de 60 px ou plus (sinon c'est le haut des lettres). Testé à la fin de tous les plans et pendant l'écriture : propre.
- Deuxième contrôle, pendant l'écriture (au tiers et aux deux tiers de chaque plan) : la main restait abîmée. Une tache noire de la base était prise pour la manche (« HEURES », 2:18-2:21). Le bâton de craie, collé à une barre, faisait revenir « IN » de « GODZIN » (« HEURINS », 2:16). Il y avait aussi des trous noirs dans les doigts, déjà là depuis craie_flacon.
- Corrigé : la main vient de la source ; une tache sombre qui ne touche pas cette main est effacée. Près de la main, la base reste telle quelle, bâton entier compris. Les trous des doigts et du bâton sont repris de la source, sauf les sous-titres d'origine. Ajout de `--coller` pour ne refaire que quelques plans.
