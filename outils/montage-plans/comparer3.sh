#!/usr/bin/env bash
# usage : bash kit/comparer3.sh <NOM pub> <NN concurrent Norra>
#   -> comparatifs/COMPARATIF3_<NOM>.mp4 : AMÉRICAINE | CONCURRENT FR | NOTRE VERSION (son : notre version)
cd /home/user/travail/CHALE
F=/home/user/mes-videos-amine-ia/outils/polices/Poppins-Bold.ttf
n=$1; c=$2
case $c in
  01|14) us=00_anglais_28s;; 02) us=02_source_Allessya;; 03) us=03_source_Annualtake;;
  05) us=05_source_mamie_Oasistrand;; 07) us=07_source_Moonycozy;; 08) us=08_source_SnowPal;;
  09) us=09_source_Alessntials;; *) echo "NN inconnu $c"; exit 1;;
esac
d() { ffprobe -v error -show_entries format=duration -of csv=p=0 "$1"; }
du=$(d sources/$us.mp4); dc=$(d sources/${c}_NORRA.mp4); dn=$(d rendu/$n.mp4)
D=$(python3 -c "print(max($du,$dc,$dn))")
lab() { # $1 entrée  $2 texte  $3 couleur fond  $4 couleur texte  $5 sortie
echo "[$1:v]fps=30,scale=480:854:flags=lanczos,setsar=1,tpad=stop_mode=clone:stop_duration=40,trim=0:$D,drawbox=x=0:y=0:w=480:h=58:color=$3:t=fill,drawtext=fontfile=$F:text='$2':fontcolor=$4:fontsize=30:x=(w-tw)/2:y=12,drawtext=fontfile=$F:text='%{eif\:t\:d}s':fontcolor=white:fontsize=26:borderw=3:bordercolor=black:x=w-tw-12:y=h-44[$5]"
}
ffmpeg -v error -y -i sources/$us.mp4 -i sources/${c}_NORRA.mp4 -i rendu/$n.mp4 -filter_complex \
"$(lab 0 "AMÉRICAINE $(printf %.0f $du)s" black@0.75 white a);$(lab 1 "CONCURRENT FR $(printf %.0f $dc)s" black@0.75 white b);$(lab 2 "NOTRE VERSION $(printf %.0f $dn)s" 0xFFD60A@0.95 black e);\
[a][b][e]hstack=3,format=yuv420p[v];[2:a]apad,atrim=0:$D[au]" -map "[v]" -map "[au]" -c:v libx264 -crf 21 -preset veryfast -c:a aac -b:a 160k -movflags +faststart comparatifs/COMPARATIF3_${n}.mp4 && echo "ok $n ($us | ${c}_NORRA | $n)"
