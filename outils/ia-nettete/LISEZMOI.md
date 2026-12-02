# IA de netteté (Real-ESRGAN) : rendre une vidéo plus nette et plus grande, gratuitement

À quoi ça sert : les pubs récupérées sont souvent petites (360x640) et floues. Agrandir simplement (lanczos) donne une image molle ; cette IA recrée de vrais détails (bords, textures). 0 €, 0 crédit, sur la machine de la session (pas besoin de carte graphique).

Licence : Real-ESRGAN, BSD-3 (usage commercial autorisé, donc les pubs). Modèles téléchargés depuis les « releases » GitHub de xinntao/Real-ESRGAN.

## Utilisation
1. Installer (environ 3 min, une fois par session) :
   `bash /home/user/mes-videos-amine-ia/outils/ia-nettete/installer.sh`
2. Agrandir la **base vidéo** (avant `rendu.py`, pour que sous-titres, badges et photos soient ensuite dessinés nets en 1080) :
   `~/.cache/sr/env/bin/python /home/user/mes-videos-amine-ia/outils/ia-nettete/agrandir.py travail/<REF>/src.mp4 <dossier 1080>/src.mp4 --taille 1080x1920`
   - `--modele general` (par défaut) : le plus net, conseillé pour la 3D et les vraies images ; `--modele anime` : plus lisse, 2 fois plus rapide (dessins animés plats).
   - `--debut 40 --duree 5` : essai sur un extrait. Toujours faire un essai et le montrer à l'élève avant la vidéo entière.
   - Reprise automatique : si la session coupe, relancer la même commande (morceaux de 1000 images dans `<sortie>_morceaux/`).
3. Ensuite, comme pour la version 1080 (MES-REGLES.md, « Qualité ») : `analyse.json` à 1080x1920, positions et tailles de la section `rendu` multipliées par l'échelle, `rendu.py`, et **une seule compression finale** (le `crf` de la fiche, 20 conseillé ; pas de recompression derrière).

## Version rapide (conseillée) : `agrandir_rapide.py`
Même modèle, mais moteur OpenVINO (Intel, Apache 2.0) + plusieurs images en parallèle + calcul INT8 calibré sur la vidéo (`--int8`) : image identique à l'œil (PSNR 45 dB), **environ 3 fois plus rapide** que `agrandir.py`.
- Installer : `bash installer.sh`, puis `pip install openvino nncf opencv-python-headless`.
- `python3 agrandir_rapide.py <entree.mp4> <sortie.mp4> --taille 1080x1920 --int8 [--debut-ia N]` (images avant N : simple agrandissement, pour un début qui sera coupé). Reprise automatique par morceaux de 1000 images.
- Source 720x1280 (« IA maximum ») : environ 1,2 s par image ; source 360x640 : bien moins.

## Temps de calcul (mesuré le 28/11/2026, processeur Xeon 4 cœurs de la session)
- Modèle général : 2,5 s par image en calcul normal, **0,5 s par image en bfloat16** (le script l'active seul si le processeur le permet : `amx_bf16` / `avx512_bf16` dans /proc/cpuinfo). Écart d'image invisible (0,16 sur 255).
- Vidéo de 8 min 23 (15 083 images) : environ 2 h 15 avec le modèle général, 1 h 10 avec le modèle animation.
- Ne pas lancer autre chose de lourd en même temps : tout ralentit (essai d'1 s : 57 s au lieu de 15 s pendant un autre calcul).
- Traiter 2 images à la fois n'accélère pas (essayé : plus lent).

## Pièges
- Source déjà en 720x1280 (FB1464, 28/11/2026) : 4 fois plus de pixels qu'une 360x640, donc environ **3 s par image** (et pas 0,5) : 4 h 10 pour 3 min 28. Annoncer le temps selon la taille de la source ; si l'élève est pressé, proposer de réduire la source de moitié avant l'IA.
- Ne pas recompresser plusieurs fois : sur MYBEET, la compression finale à 98 Mo (1,45 Mbit/s pour 8 min en 1080) faisait perdre 15 % de netteté, plus que l'agrandissement lui-même. Compter environ 300 Mo pour 8 min avec l'IA (crf 20), envoyés dans la conversation (pas GitHub, limité à 100 Mo).
- Le débruitage `hqdn3d` de la méthode 1080 simple efface un peu de texture : inutile avec l'IA.

## Entrée de l'IA : la SOURCE hors bande, jamais la sortie de l'effaceur entière (leçon FB1464, 29/11/2026)
La sortie de Vmake (ou de tout effaceur en ligne) est recompressée : des carrés de 8 px apparaissent sur tout le tableau. L'IA de netteté les rend bien nets. Avant l'IA, recomposer : source (avec les mots traduits) partout, et vidéo nettoyée seulement dans la bande des sous-titres. Garder aussi les fichiers intermédiaires sans perte (ou en crf 12 au plus) et en petit nombre : une seule compression visible.
- Rattrapage si c'est déjà fait : `deblocs_1080.py <base_1080.mp4> <src_720.mp4> <vmake_zones.json> <sortie.mp4> --sigma 3 --seuil 14 --coring 3`. Il reprend le fond lisse de la source et garde la netteté de l'IA. Il ne touche ni la bande ni les vrais changements (mots refaits, étiquette, ajouts à la craie). Environ 1 s par image : le couper en 3 avec `--plage a-b` lancés ensemble (`xargs -P 3`), puis les recoller (`ffmpeg -f concat -c copy`). Toujours `--test` sur quelques images d'abord.

## composer_ia.py : préparer l'entrée de l'IA (à faire AVANT agrandir.py / agrandir_rapide.py)
`python3 outils/ia-nettete/composer_ia.py <src_720.mp4> <nettoyee_720.mp4> <vmake_zones.json> <ia_entree.mp4> [--bande 840,990]`
- Source (mots traduits compris) partout ; vidéo nettoyée seulement sur les anciens sous-titres de la bande, avec 16 px de marge et un fondu dans l'espace et dans le temps (±6 images, pas de saut quand un sous-titre apparaît).
- Les zones de l'effaceur hors de la bande sont de fausses détections (des dessins) : la source est gardée.
- Sortie sans perte (qp 0), environ 4 s par image en 720. Ensuite : `agrandir_rapide.py ia_entree.mp4 base_ia.mp4 --taille 1080x1920 --int8`.

## Sans perte quand la vidéo est encore retouchée ensuite
Ajouter `--sans-perte` à `agrandir_rapide.py` (morceaux en `-qp 0`, environ 1 Go par 1000 images en 1080) : la seule compression se fait au rendu final.
