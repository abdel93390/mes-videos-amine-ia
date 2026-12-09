#!/usr/bin/env bash
# usage : bash comparer_approches.sh <sortie.mp4> <pub d'origine> <concurrent> <approche1.mp4> [approche2.mp4] [approche3.mp4]
#   -> ORIGINALE | CONCURRENT FR | APPROCHE 1 | APPROCHE 2 | APPROCHE 3 côte à côte (480 px chacune),
#      durée et compteur de secondes sur chaque vidéo, son de l'approche 1.
#   Étiquettes changeables : ETIQ1="AMÉRICAINE" ETIQ2="CONCURRENT FR" bash comparer_approches.sh ...
F=$(dirname "$0")/../polices/Poppins-Bold.ttf
out=$1; shift
[ $# -ge 3 ] || { echo "usage : $0 <sortie.mp4> <origine> <concurrent> <approche1> [approche2] [approche3]"; exit 1; }
E1=${ETIQ1:-ORIGINALE}; E2=${ETIQ2:-CONCURRENT FR}
d() { ffprobe -v error -show_entries format=duration -of csv=p=0 "$1"; }
D=$(for f in "$@"; do d "$f"; done | sort -g | tail -1)
lab() { echo "[$1:v]fps=30,scale=480:854:flags=lanczos,setsar=1,tpad=stop_mode=clone:stop_duration=60,trim=0:$D,drawbox=x=0:y=0:w=480:h=58:color=$3:t=fill,drawtext=fontfile=$F:text='$2':fontcolor=$4:fontsize=30:x=(w-tw)/2:y=12,drawtext=fontfile=$F:text='%{eif\:t\:d}s':fontcolor=white:fontsize=26:borderw=3:bordercolor=black:x=w-tw-12:y=h-44[v$1]"; }
fc=""; st=""; k=0
for f in "$@"; do
  case $k in 0) e="$E1"; c=black@0.75; t=white;; 1) e="$E2"; c=black@0.75; t=white;; *) e="APPROCHE $((k-1))"; c=0xFFD60A@0.95; t=black;; esac
  fc="$fc$(lab $k "$e $(printf %.0f $(d "$f"))s" $c $t);"; st="$st[v$k]"; k=$((k+1))
done
ffmpeg -v error -y $(for f in "$@"; do printf -- '-i %s ' "$f"; done) -filter_complex "${fc}${st}hstack=$k,format=yuv420p[v];[2:a]apad,atrim=0:$D[au]" \
  -map "[v]" -map "[au]" -c:v libx264 -crf 22 -preset veryfast -c:a aac -b:a 160k -movflags +faststart "$out" && echo "ok $out"
