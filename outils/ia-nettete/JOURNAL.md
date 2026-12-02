# Journal de l'IA de netteté

## v1 — 28/11/2026 (pub MYBEET → Betalia, 3D animée, 360x640 → 1080x1920)
- Revue seconde par seconde de la version 1080 « lanczos » : environ 30 % de petits détails perdus par rapport à l'original (87 % gardés après l'agrandissement + débruitage, 82 % après le rendu, 70 % après la compression finale à 98 Mo).
- Essai sur 3 extraits de 5 s (gros plan du garçon, globules, chantier) : comparaison « actuelle / IA animation / IA générale » envoyée à l'élève. Générale = la plus nette (échafaudage, briques) ; animation = plus lisse. L'élève a choisi la générale.
- Vitesse : 2,52 s/image (général) et 1,40 s/image (animation) en float32 ; channels_last : 1,61 s ; **bfloat16 + channels_last : 0,49 s** (processeur avec AMX). 10 h 30 → environ 2 h 15 pour 8 min.
- Outil rangé ici (installer.sh, sr.py, agrandir.py), testé depuis le dépôt sur 1 s de vidéo (30 images, 1080x1920).
- Vidéo entière (MYBEET, 15 083 images) le 28/11 : agrandissement IA 1 h 48 (6 476 s, 0,43 s/image hors essais), rendu.py en 1080 : 13 min (machine libre), contrôle et comparaison : 7 min.
- Résultat : détails (variance du laplacien, ramenée à 360x640, bandeau exclu) **3,2 fois ceux de l'original** (médiane), contre 0,9 pour la version lanczos ; 5 secondes sur 503 sous 0,9 (écrans noirs, photos). Aucune trace d'origine ni écart anormal.
- Fichier final crf 20 : 303 Mo pour 8 min 23 (4,7 Mbit/s : l'IA ajoute du détail, donc plus lourd que les 200 Mo prévus). Envoyé tel quel dans la conversation, sans problème ; la comparaison 3 vidéos (crf 22, plafond 2 500k) : 158 Mo.
- Avis de l'élève sur l'extrait de 30 s : « c'est parfait » → IA de netteté par défaut (MES-REGLES.md).

## v2 — 28/11/2026 (MYBEET, source HD 720x1280 récupérée dans la bibliothèque Meta)
- HD simple / HD + IA depuis 540 / HD + IA depuis 720 comparés en zoom : l'élève a choisi l'IA depuis 720 (« maximum »), la plus nette en gardant les vraies rides.
- Temps sur 720x1280 : torch bf16 3,3 s/image ; OpenVINO bf16 1,93 s ; OpenVINO débit (4 requêtes en parallèle) 1,66 s ; OpenVINO INT8 (nncf, 17 morceaux 256x256 de calibration) environ 30 % de mieux encore, écart 1,06/255 (PSNR 45 dB), invisible. 10 000 images : environ 3 h 15 au lieu de 9 h.
- Ne pas lancer l'IA pendant un autre gros calcul (effacement, montage) : tout ralentit, et la conversion du modèle en pleine taille avait manqué de mémoire (convertir avec une petite entrée 64x64 et une taille dynamique).
- Outil `agrandir_rapide.py` testé depuis le dépôt (60 images, 30 IA + 30 lanczos, 1080x1920).

## 29/11/2026 — carrés sur le tableau (FB1464 v08)
- L'IA a reçu `clean_vmake.mp4` entière (sortie Vmake recompressée) : carrés de 8 px sur tout le tableau, bien visibles après l'IA (par ex. 1:27, en haut à droite). La v07, agrandie depuis la source hors bande, ne les avait pas. Vu en comparant la v07 et la v08, après 3 h 30 d'IA.
- Rattrapé avec deblocs_1080.py (σ 3, seuil 14, coring 3) : le fond redevient lisse comme la source, et la craie, les mots et le flacon restent nets.
- 1re version de deblocs_1080 : elle corrigeait aussi la lumière d'ensemble (la base IA était plus sombre que la source de 9 niveaux sur certains plans). Comme la bande des sous-titres n'est pas corrigée, elle ressortait en rectangle plus sombre (effet « repassé »). Vu en vérifiant la comparaison, avant d'envoyer. Désormais, seul le motif des carrés est corrigé (passe-bande σ 3 à 20) : le ton de la base reste le même partout.

## 02/12/2026 — MYB3 v16 : netteté sur la fin d'une vidéo déjà finie (`nettete_video_finie.py`)
- L'élève : « la qualité est ridicule à partir de 1:18 » (plans animés mous). IA de netteté passée seulement sur 1:18,5-1:25,4 (207 images) d'une vidéo finie.
- Image ramenée en 360x640 (INTER_AREA) puis x4 puis 1080 : contours plus nets qu'en partant de 540x960 ; 0,5 s par image (bf16, 4 cœurs), 104 s pour 207 images.
- Sous-titres : masque exact du calque (fiche.rendu.textes, alpha), dilaté 7 px et adouci, dans lequel l'image d'origine est gardée -> sous-titres aussi nets qu'avant.
- Carte de fin produit non touchée (déjà nette ; fondu enchaîné repéré à l'écart à la dernière image : 2563-2568).
- Recollage : `outils/remplacement-pot-wan/remplacer_plans.py video.mp4 sortie.mp4 clip.mkv:2356 --crf 16` (19 pour la copie GitHub < 100 Mo).
- 2 étapes car rendu.py (PIL) et torch sont dans 2 environnements : `ETAPE=masques ~/.cache/outils-env/bin/python ... ` puis `ETAPE=ia ~/.cache/sr/env/bin/python ...`.
- Limite : un plan très mou (confettis 1:20) ne devient que un peu plus net.
