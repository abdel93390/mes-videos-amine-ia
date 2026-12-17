#!/usr/bin/env bash
# usage : bash lumiere_rouge.sh <source.mp4> <sortie.mp4> "<i0-i1:x0,y0,x1,y1;...>" [teinte]
# Passe au rouge la lumière verte ou bleue d'un bouton, dans les images i0 à i1 et la zone x0,y0,x1,y1 (pixels de la source).
# Hors de la lumière : identique au pixel près. Sortie sans perte (libx264 -qp 0), même format de couleurs (4:4:4 gardé), son copié.
# teinte : rouge visé, échelle OpenCV 0-180 (179 = rouge de la lumière d'origine de la pub Nonberry) ; mesurer celle de la pub.
set -e
src=$1; out=$2; plages=$3; teinte=${4:-179}; ici="$(cd "$(dirname "$0")" && pwd)"
read W H R <<< "$(ffprobe -v error -select_streams v:0 -show_entries stream=width,height,r_frame_rate -of csv=p=0 "$src" | tr ',' ' ')"
ffmpeg -v error -i "$src" -f rawvideo -pix_fmt yuv444p - \
 | LARGEUR=$W HAUTEUR=$H TEINTE=$teinte PLAGES="$plages" python3 "$ici/lumiere_rouge.py" \
 | ffmpeg -v error -y -f rawvideo -pix_fmt yuv444p -s ${W}x${H} -r "$R" -i - -i "$src" -map 0:v -map 1:a? -c:v libx264 -qp 0 -preset medium -pix_fmt yuv444p -c:a copy "$out"
echo "écrit : $out"
