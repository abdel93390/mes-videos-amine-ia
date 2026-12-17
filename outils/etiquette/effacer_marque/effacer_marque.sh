#!/usr/bin/env bash
# usage : bash effacer_marque.sh <source.mp4> <zones.py> <sortie.mp4>
# Efface un nom/logo de marque sur une surface unie, dans les images listées par zones.py ; le reste est identique au pixel près.
# Sortie sans perte (libx264 -qp 0), son copié. Zones à choisir à la main sur les images (voir LISEZMOI.md).
# v2 : garde le format de couleurs de la source (yuv444p ou yuv420p) au lieu de tout passer en yuv420p.
set -e
src=$1; zones=$(realpath "$2"); out=$3; ici="$(cd "$(dirname "$0")" && pwd)"
read W H R <<< "$(ffprobe -v error -select_streams v:0 -show_entries stream=width,height,r_frame_rate -of csv=p=0 "$src" | tr ',' ' ')"
PF=$(ffprobe -v error -select_streams v:0 -show_entries stream=pix_fmt -of csv=p=0 "$src")
case "$PF" in yuv444p|yuv420p) ;; *) PF=yuv420p ;; esac
ffmpeg -v error -i "$src" -f rawvideo -pix_fmt $PF - \
 | LARGEUR=$W HAUTEUR=$H PIXFMT=$PF ZONES="$zones" python3 "$ici/effacer_marque.py" \
 | ffmpeg -v error -y -f rawvideo -pix_fmt $PF -s ${W}x${H} -r "$R" -i - -i "$src" -map 0:v -map 1:a? -c:v libx264 -qp 0 -preset medium -pix_fmt $PF -c:a copy "$out"
echo "écrit : $out"
