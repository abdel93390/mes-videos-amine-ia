R=/tmp/claude-0/s/207627840059/scratchpad/main/outils; L=LIVRAISON; S=/tmp/claude-0/s/207627840059/scratchpad
for k in "$@"; do n=chale_froid_$k
bash $R/son/niveau.sh $k/brut.mp4 $k/final.mp4 >/dev/null 2>&1 || echo "$k son ECHEC"
cp $k/final.mp4 $L/videos_9x16/${n}_FR_9x16.mp4
python3 $R/rendu-1080/version_3x4.py $k/final.mp4 $L/videos_3x4/${n}_FR_3x4.mp4 --bande 1440:1560 --sans-boites >/dev/null 2>&1 || echo "$k 3x4 ECHEC"
bash $R/rendu-1080/comparer.sh $L/comparatifs/${n}_comparatif.mp4 "ORIGINAL (concurrent)" $k/src.mp4 "NOTRE VERSION" $k/final.mp4 >/dev/null 2>&1 || echo "$k comp ECHEC"
D=$(ffprobe -v error -show_entries format=duration -of csv=p=0 $k/final.mp4); ffmpeg -v error -y -i $k/final.mp4 -vf "fps=10/$D,scale=200:-2,drawtext=text='$k':fontcolor=yellow:fontsize=18,tile=10x1" -frames:v 1 $k/ctl.jpg
ffmpeg -v error -y -i $L/videos_3x4/${n}_FR_3x4.mp4 -vf "fps=10/$D,scale=200:-2,tile=10x1" -frames:v 1 $k/ctl34.jpg
ffmpeg -v error -y -i $k/final.mp4 -ac 1 -ar 16000 $S/a.mp3; echo "== $k"; curl -s https://api.groq.com/openai/v1/audio/transcriptions -H "Authorization: Bearer $GROQ_API_KEY" -F file=@$S/a.mp3 -F model=whisper-large-v3 -F language=fr -F response_format=text; echo; sleep 7
done
