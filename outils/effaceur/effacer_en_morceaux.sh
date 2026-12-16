#!/usr/bin/env bash
# Effaceur sur une vidéo LONGUE, en morceaux, avec 2 travailleurs en parallèle (2 cœurs chacun) : environ 2 fois plus rapide
# qu'un seul effaceur sur 4 cœurs, et rien n'est perdu quand une tâche de fond est coupée (limite de 2 h) : relancer reprend.
# Usage (lancer DEUX fois en même temps, chacune en tâche de fond suivie avec un délai de 2 h) :
#   bash effacer_en_morceaux.sh <source.mp4> <dossier> [--budget 80] [--morceau 1000] [options de effacer.sh : --bande Y0 Y1 --jaune ...]
#   --budget : minutes après lesquelles le travailleur ne prend plus de nouveau morceau (il finit le sien et s'arrête).
# Quand tous les morceaux sont faits, le dernier travailleur colle tout : <dossier>/clean.mp4 (même nombre d'images que la source).
# Un morceau sans sous-titre (carte de fin, plan muet) est repris tel quel, dans le même format.
# Mesuré sur MYBEET 8 min 23 en 720x1280 (02/12/2026) : 13 min par morceau de 1000 images et par travailleur,
# contre 48 images/min pour un seul effaceur ; deux effaceurs lancés sans --fils se gênent (l'un tombait à 1,8 images/min).
set -u
src=$1; D=$2; shift 2; budget=80; T=1000; opts=()
while [ $# -gt 0 ]; do case "$1" in --budget) budget=$2; shift 2;; --morceau) T=$2; shift 2;; *) opts+=("$1"); shift;; esac; done
ici="$(cd "$(dirname "$0")" && pwd)"; mkdir -p "$D"; t0=$(date +%s)
IFS=, read W H NB < <(ffprobe -v error -count_packets -select_streams v:0 -show_entries stream=width,height,nb_read_packets -of csv=p=0 "$src")
[ "${NB:-0}" -gt 0 ] || { echo "vidéo illisible : $src"; exit 1; }
for f in "$D"/*.lock; do [ -e "$f" ] || continue; kill -0 "$(cat "$f")" 2>/dev/null || rm -f "$f"; done
for a in $(seq 0 $T $((NB-1))); do
  b=$((a+T-1)); [ $b -ge $NB ] && b=$((NB-1)); n=$(printf '%06d' $a)
  [ -f "$D/clean_$n.mp4" ] && continue
  ( set -o noclobber; echo $$ > "$D/m_$n.lock" ) 2>/dev/null || continue
  if [ $(( ($(date +%s)-t0)/60 )) -ge $budget ]; then rm -f "$D/m_$n.lock"; break; fi
  echo "morceau $a-$b : début $(TZ=Europe/Paris date +%H:%M)"
  ffmpeg -v error -y -i "$src" -vf "select='between(n\,$a\,$b)',setpts=N/FRAME_RATE/TB" -an -c:v libx264 -qp 0 -preset ultrafast -pix_fmt yuv444p "$D/src_$n.mp4"
  if bash "$ici/effacer.sh" "$D/src_$n.mp4" "$D/tmp_$n.mp4" "${opts[@]}" --fils 2 > "$D/log_$n.txt" 2>&1; then mv "$D/tmp_$n.mp4" "$D/clean_$n.mp4"
  elif grep -q "AUCUN sous-titre" "$D/log_$n.txt"; then  # rien à effacer : images reprises telles quelles, même format que l'effaceur
    ffmpeg -v error -i "$D/src_$n.mp4" -f rawvideo -pix_fmt rgb24 - | ffmpeg -v error -y -f rawvideo -pix_fmt rgb24 -s ${W}x${H} -r 30 -i - -c:v libx264 -crf 16 -pix_fmt yuv420p "$D/clean_$n.mp4"
    echo "  (aucun sous-titre : images gardées)"
  else echo "  ERREUR, voir $D/log_$n.txt"; fi
  rm -f "$D/src_$n.mp4" "$D/m_$n.lock"
  echo "morceau $a-$b : fin $(TZ=Europe/Paris date +%H:%M) $(tr '\r' '\n' < "$D/log_$n.txt" | grep -v '%' | grep fini | tail -1)"
done
faits=$(ls "$D"/clean_0*.mp4 2>/dev/null | wc -l); total=$(( (NB+T-1)/T ))
echo "travailleur $$ arrêté $(TZ=Europe/Paris date +%H:%M) ; morceaux faits : $faits/$total"
if [ "$faits" -eq "$total" ] && [ ! -f "$D/clean.mp4" ] && ! ls "$D"/*.lock >/dev/null 2>&1; then
  (cd "$D" && ls clean_0*.mp4) | sed "s/.*/file '&'/" > "$D/liste.txt"   # noms seuls : ffmpeg lit les chemins à partir du dossier de la liste (bug du 16/12 avec un dossier relatif)
  ffmpeg -v error -y -f concat -safe 0 -i "$D/liste.txt" -c copy "$D/clean.mp4"
  echo "collé : $D/clean.mp4 ($(ffprobe -v error -count_packets -select_streams v:0 -show_entries stream=nb_read_packets -of csv=p=0 "$D/clean.mp4") images sur $NB)"
fi
