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
3. `~/.cache/sr/env/bin/python /home/user/mes-videos-amine-ia/outils/levres-ia/levres_musetalk.py plan_360.mp4 voix.wav plan_levres.mp4 --fps 30`
4. `agrandir.py` (IA de netteté) puis couleurs de la vidéo, puis recoller seulement la bouche dans la vidéo 1080 (zone où le résultat diffère de l'entrée, élargie et adoucie) : voir `travail/essai_levres` de MB1470 dans JOURNAL.md.
Visage repéré par YuNet (OpenCV, MIT) ; pas de mmpose ni d'analyse du visage (impossibles à installer ici) : le bas du visage est recollé dans une ellipse adoucie.

## LatentSync (démo en ligne)
`Client('fffiloni/LatentSync').predict(input_video_path=handle_file(plan), input_audio_path=handle_file(voix), api_name='/generate_lip_sync_video')`.
La sortie est à 25 i/s : l'image k correspond à peu près à l'image 1,2 × k − 2 de l'entrée. Chercher pour chaque image la meilleure correspondance sur le haut du visage avant de recoller la bouche.
