set -u
cd /home/user/travail/LOT_FROID; R=/tmp/claude-0/s/207627840059/scratchpad/main/outils
for k in "$@"; do
D=$(ffprobe -v error -show_entries format=duration -of csv=p=0 $k/base.mp4)
echo "== $k $D"
SANS_FOND=1 AVANCE=0.25 GAP=0.08 DUREE=$D python3 finir.py $k $k/base.mp4 --sortie $k/brut.mp4 | awk '{ if (match($0,/retard [+-][0-9.]+/)) { r=substr($0,RSTART+7,RLENGTH-7)+0; if (r>0.8 || r<-1.2) print } if (match($0,/tempo x[0-9.]+/)) { t=substr($0,RSTART+7,RLENGTH-7)+0; if (t>1.15) print "  vite:",$0 } } /fin de|silences|dépasse/ {print}'
done
