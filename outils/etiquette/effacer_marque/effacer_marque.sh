#!/usr/bin/env bash
# usage : bash effacer_marque.sh <source.mp4> <zones.py> <sortie.mp4>
# Efface un nom/logo de marque sur une surface unie, dans les images listées par zones.py ; le reste est identique au pixel près.
# Sortie sans perte (libx264 -qp 0), son copié. Zones à choisir à la main sur les images (voir LISEZMOI.md).
set -e
src=$1; zones=$(realpath "$2"); out=$3; ici="$(cd "$(dirname "$0")" && pwd)"
read W H R <<< "$(ffprobe -v error -select_streams v:0 -show_entries stream=width,height,r_frame_rate -of csv=p=0 "$src" | tr ',' ' ')"
ffmpeg -v error -i "$src" -f rawvideo -pix_fmt yuv420p - \
 | LARGEUR=$W HAUTEUR=$H ZONES="$zones" python3 "$ici/effacer_marque.py" \
 | ffmpeg -v error -y -f rawvideo -pix_fmt yuv420p -s ${W}x${H} -r "$R" -i - -i "$src" -map 0:v -map 1:a? -c:v libx264 -qp 0 -preset medium -pix_fmt yuv420p -c:a copy "$out"
echo "écrit : $out"
