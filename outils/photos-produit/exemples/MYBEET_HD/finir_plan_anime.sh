#!/usr/bin/env bash
# bash finir.sh <nom> <N images> [debut_s] [fin_s] : plan Kling -> (partie utile) -> N images à 30 i/s en 720 -> IA de netteté 1080 sans perte
set -e; cd /home/user/amine-monteur-video-ia/travail/MYBEET_HD/kie_video; O=/home/user/mes-videos-amine-ia/outils
n=$1; N=$2; src=sorties/$n.mp4
if [ -n "$3" ]; then ffmpeg -v error -y -i $src -ss $3 -to $4 -an -c:v libx264 -qp 0 -preset ultrafast -pix_fmt yuv444p ${n}_partie.mp4; src=${n}_partie.mp4; fi
~/.cache/sr/env/bin/python $O/photos-produit/retemps.py $src ${n}_$N.mp4 $N --taille 720x1280
rm -rf ${n}_1080.mp4 ${n}_1080.mp4_morceaux
~/.cache/sr/env/bin/python $O/ia-nettete/agrandir_rapide.py ${n}_$N.mp4 ${n}_1080.mp4 --taille 1080x1920 --int8 --sans-perte 2>&1 | tail -2
ffprobe -v error -count_frames -select_streams v -show_entries stream=nb_read_frames,width,height -of csv=p=0 ${n}_1080.mp4
