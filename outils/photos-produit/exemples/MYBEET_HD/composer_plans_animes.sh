#!/usr/bin/env bash
# Assemble les plans animés (1080 sans perte) en clips à insérer : photos_14126_anim2.mp4 (543 images) et anim_12142.mp4 (39 images)
set -e; cd /home/user/amine-monteur-video-ia/travail/MYBEET_HD
V=kie_video; E="-an -c:v libx264 -qp 0 -preset ultrafast -pix_fmt yuv444p -r 30"
ffmpeg -v error -y -i photos/photos_14126_anim.mp4 -i $V/k758a_1080.mp4 -i $V/k758b_1080.mp4 -i $V/k804_1080.mp4 -i $V/k806_1080.mp4 -i $V/badge_2plus1.png \
 -filter_complex "[0:v]trim=start_frame=0:end_frame=215,setpts=PTS-STARTPTS[a];[1:v]setpts=PTS-STARTPTS[b];[2:v]setpts=PTS-STARTPTS[c];\
[0:v]trim=start_frame=288:end_frame=400,setpts=PTS-STARTPTS[d];[3:v]setpts=PTS-STARTPTS[e];[4:v][5:v]overlay=0:0,setpts=PTS-STARTPTS[f];\
[a][b][c][d][e][f]concat=n=6:v=1:a=0,format=yuv444p[v]" -map "[v]" $E photos/photos_14126_anim2.mp4
cp $V/k644_1080.mp4 photos/anim_12142.mp4
for f in photos/photos_14126_anim2.mp4 photos/anim_12142.mp4; do echo "$f $(ffprobe -v error -count_frames -select_streams v -show_entries stream=nb_read_frames,width,height,pix_fmt -of csv=p=0 $f)"; done
