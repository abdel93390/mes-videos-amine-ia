#!/usr/bin/env bash
# Version 4:5 (1080x1350, fil d'actualité Meta) d'une vidéo 9:16 : toute l'image gardée (badges du bas compris), au centre, sur un fond flou de la même vidéo.
# Usage : bash version_4x5.sh <entree_9x16.mp4> <sortie_4x5.mp4>
set -e
ffmpeg -v error -y -i "$1" -filter_complex "[0:v]split[a][b];[a]scale=1080:1350:force_original_aspect_ratio=increase,crop=1080:1350,boxblur=30:5,eq=brightness=-0.08[bg];[b]scale=-2:1350:flags=lanczos[fg];[bg][fg]overlay=(W-w)/2:0,format=yuv420p[v]" -map "[v]" -map 0:a? -c:v libx264 -crf 20 -preset medium -c:a copy -movflags +faststart "$2"
echo "écrit : $2"
