# Lèvres IA : faire bouger la bouche sur la voix française (gratuit)

Deux outils gratuits dont la licence autorise les pubs (Wav2Lip : interdit, licence non commerciale).
- **MuseTalk 1.5** (Tencent, licence MIT) : tourne sur la machine de la session, sans quota. Environ 3 s par image (150 images = 8 min).
  À savoir : ses auteurs signalent que le modèle a été entraîné en partie sur HDTF (vidéos YouTube) et conseillent de voir avec les ayants droit pour un usage commercial : zone grise, à dire à l'élève.
- **LatentSync** (ByteDance, licence OpenRAIL++) : démo gratuite en ligne `fffiloni/LatentSync` (gradio_client, clé Hugging Face gratuite en secret réseau pour `fffiloni-latentsync.hf.space`). Quota : **un seul plan de 5 s par jour**. Sort à 25 i/s et coupe la fin (4,48 s pour 5 s).

## Astuce : bouche nette
Faire les lèvres sur la **petite image d'origine** (360x640, visage d'environ 120x190 px, la taille où ces modèles travaillent), puis passer le résultat dans l'IA de netteté (`outils/ia-nettete/agrandir.py`) et les mêmes couleurs que la vidéo. Sinon la bouche ressort floue sur une image 1080 nette (essai IGDGB du 28/11/2026).

## MuseTalk
1. `bash /home/user/mes-videos-amine-ia/outils/levres-ia/installer.sh` (une fois par session, environ 2 min, 3,9 Go de modèles).
2. Plan à la taille d'origine (`plan_360.mp4`, base effacée et corrigée) + voix française seule, sans écho (`voix.wav`, 16 kHz).
2b. **Contrôler la liste des passages avant le calcul** (toute une vidéo = des heures) :
   `python3 /home/user/mes-videos-amine-ia/outils/levres-ia/controle_passages.py base_720.mp4 passages.json --planches dossier`
   (`passages.json` : `[[plan, perso, x, y, a, b, [lignes]], ...]`). Il faut « 0 à voir », puis regarder les planches en entier : sur chaque passage, la 1re, la dernière et l'image du milieu montrent le personnage qui parle, point rouge sur son visage. Un changement de plan peu visible (même pièce) ou un fondu au noir échappe à une détection simple des coupes : un seul passage mélangeait alors le papi et la femme (MYBEET, 02/12/2026).
3. `~/.cache/sr/env/bin/python /home/user/mes-videos-amine-ia/outils/levres-ia/levres_musetalk.py plan_360.mp4 voix.wav plan_levres.mp4 --fps 30`
   Toute une vidéo : `--lot travaux.json --bf16` (modèle chargé une fois, 2 fois plus rapide ; environ 2 s par image, 3 100 images = 1 h 50 : au-delà de 2 h, couper en deux lots).
4. **Vérifier** avant d'aller plus loin : `~/.cache/sr/env/bin/python .../verifier_levres.py travaux.json` → refaire les passages « À REFAIRE ».
5. Mettre les sorties bout à bout, `agrandir.py` (IA de netteté), couleurs de la vidéo, puis
   `python3 .../recoller_levres.py base_1080.mp4 travaux.json levres_1080.mp4 sortie.mp4` : recolle seulement la bouche et remet la texture d'origine de la barbe et de la peau.
Base déjà en 720x1280 (source HD) : faire MuseTalk directement sur la base 720 (visage d'environ 250 px), puis `recoller_meme_taille.py base_720.mp4 travaux.json sortie_720.mp4` (même recollage, sans agrandir) AVANT l'IA de netteté (MB1470 HD, 02/12/2026).
**IA de netteté sur la bouche seule** (plus rapide, même rendu) quand la base est déjà passée à l'IA : `~/.cache/sr/env/bin/python ia_bouche_seule.py base_720.mp4 sortie_720.mp4 base_ia_1080.mp4 images.json <base_ia>_int8.xml levres_ia.mp4` : seule la zone changée par MuseTalk repasse dans l'IA (6 % de l'image), le reste est la base IA telle quelle ; sortie = les images de `images.json`, à donner au compositeur (`--base-levres`, `--levres-images`). Essai MYBEET (322 images) : 64 s, écart moyen 1,8 niveau avec l'IA sur l'image entière (invisible), 0 ailleurs.
**Remonter la vidéo finie avec les lèvres** : `python3 composer_hd_levres.py <base_ia_segment.mp4> <finie.mp4> <sortie.mp4> --debut-finie N --images 1000 --muet --karaoke plan.json --base-levres levres_ia.mp4 --levres-images images.json [--levres-retour a-b]`, un segment de 1000 images à la fois (2 en même temps), puis assemblage + `outils/son/niveau.sh`. Vérifier que chaque segment a bien son nombre d'images avant d'assembler (un segment coupé net donne une vidéo trop courte sans message).
**Contrôle final** : `python3 comparer_bouches.py avant.mp4 apres.mp4 passages.json dossier` : planches avant | après de chaque passage + écart image par image ; regarder toutes les planches, et zoomer sur les fins de réplique dans un fondu au noir : MuseTalk y laisse parfois une tache sombre au coin de la bouche → `--levres-retour a-b` (la bouche revient en fondu à celle d'origine).
**Calculs longs (règle de l'élève, 03/12/2026 : « découpe et accélère »)** : une tâche de fond est coupée au bout de 2 h ; découper en étapes de moins de 2 h, chacune lancée à part et qui reprend où elle s'est arrêtée (MuseTalk : lots de moins de 1 h 45, environ 2,1 à 2,8 s par image seul ; `agrandir_rapide.py --max-morceaux`). Un seul gros calcul à la fois, sauf la composition des segments (2 en même temps sur 4 cœurs).
Plusieurs visages dans le plan : 4e élément `[x, y]` dans le lot (où est la personne qui parle) ; le visage est ensuite suivi d'une image à l'autre.
Visage repéré par YuNet (OpenCV, MIT), le **plus sûr** et non le plus grand (une cheminée a été prise pour un visage) ; pas de mmpose ni d'analyse du visage (impossibles à installer ici) : le bas du visage est recollé dans une ellipse adoucie.

## LatentSync (démo en ligne)
`Client('fffiloni/LatentSync').predict(input_video_path=handle_file(plan), input_audio_path=handle_file(voix), api_name='/generate_lip_sync_video')`.
La sortie est à 25 i/s : l'image k correspond à peu près à l'image 1,2 × k − 2 de l'entrée. Chercher pour chaque image la meilleure correspondance sur le haut du visage avant de recoller la bouche.
