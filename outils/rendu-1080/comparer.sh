#!/usr/bin/env bash
# Vidéo comparative : 2 vidéos ou plus côte à côte, synchronisées, avec une étiquette en haut de chacune ; son de la dernière.
# Usage : bash comparer.sh <sortie.mp4> "<étiquette 1>" <video1> "<étiquette 2>" <video2> ["<étiquette 3>" <video3>]
# Ex. (pubs courtes) : bash comparer.sh comp.mp4 "AMÉRICAINE" us.mp4 "CONCURRENT FR" fr.mp4 "NOTRE VERSION" nous.mp4
# v2 (09/12/2026) : vidéos de durées différentes gardées en ENTIER (la plus courte reste figée sur sa dernière image),
# durée de chaque vidéo ajoutée à son étiquette, compteur de secondes en bas à droite, dernière étiquette en jaune.
# Chaque partie en 540x960 (vertical). Moins de 200 Mo pour 8 min.
set -e
out=$1; shift; F="$(cd "$(dirname "$0")/.." && pwd)/polices/Poppins-Bold.ttf"
args=(); vids=(); labs=()
while [ $# -ge 2 ]; do labs+=("$1"); vids+=("$2"); args+=(-i "$2"); shift 2; done
n=${#vids[@]}
duree() { ffprobe -v error -show_entries format=duration -of csv=p=0 "$1"; }
D=0; durs=()
for v in "${vids[@]}"; do d=$(duree "$v"); durs+=("$d"); D=$(python3 -c "print(max($D,$d))"); done
filt=""; lab=""
for i in $(seq 0 $((n-1))); do
  t=$(python3 -c "d=float('${durs[$i]}');print('%.1f s'%d if d<60 else '%d min %02d'%(d//60,round(d%60)))" | sed 's/\./,/')
  e=$(printf '%s · %s' "${labs[$i]}" "$t" | sed "s/'/’/g; s/:/\\\\:/g")
  if [ $i -eq $((n-1)) ]; then c="fontcolor=black:boxcolor=0xFFD60A@0.95"; else c="fontcolor=white:boxcolor=black@0.65"; fi
  filt+="[$i:v]fps=30,scale=540:960:flags=lanczos,setsar=1,tpad=stop_mode=clone:stop_duration=$D,trim=0:$D,setpts=PTS-STARTPTS,"
  filt+="drawtext=fontfile=$F:text='$e':fontsize=28:$c:box=1:boxborderw=12:x=(w-tw)/2:y=24,"
  filt+="drawtext=fontfile=$F:text='%{eif\:t\:d} s':fontsize=26:fontcolor=white:borderw=3:bordercolor=black:x=w-tw-14:y=h-46[v$i];"
  lab+="[v$i]"
done
a=$((n-1))
if ffprobe -v error -select_streams a -show_entries stream=index -of csv=p=0 "${vids[$a]}" | grep -q .; then
  ffmpeg -v error -y "${args[@]}" -filter_complex "${filt}${lab}hstack=inputs=$n,format=yuv420p[v];[$a:a]apad,atrim=0:$D[au]" -map "[v]" -map "[au]" -c:v libx264 -preset medium -crf 22 -maxrate 2500k -bufsize 5000k -c:a aac -b:a 128k -movflags +faststart "$out"
else
  ffmpeg -v error -y "${args[@]}" -filter_complex "${filt}${lab}hstack=inputs=$n,format=yuv420p[v]" -map "[v]" -c:v libx264 -preset medium -crf 22 -maxrate 2500k -bufsize 5000k -movflags +faststart "$out"
fi
echo "écrit : $out ($(printf '%s ' "${durs[@]}")s)"
