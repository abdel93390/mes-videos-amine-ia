"""Copie A en remplaçant les images des plages par celles de B. Usage : python3 remplacer_plages.py A.mp4 B.mp4 "a-b,c-d" sortie.mp4"""
import sys, subprocess
A, B, P, S = sys.argv[1:5]; R = [tuple(map(int, x.split('-'))) for x in P.split(',')]
W, H = 1080, 1920; n = W * H * 3
ra = subprocess.Popen(['ffmpeg', '-v', 'error', '-i', A, '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], stdout=subprocess.PIPE)
rb = subprocess.Popen(['ffmpeg', '-v', 'error', '-i', B, '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], stdout=subprocess.PIPE)
w = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', '30', '-i', '-',
                      '-c:v', 'libx264', '-crf', '12', '-preset', 'veryfast', '-pix_fmt', 'yuv420p', S], stdin=subprocess.PIPE)
k = 0; m = 0
while True:
    x = ra.stdout.read(n)
    if len(x) < n: break
    y = rb.stdout.read(n)
    if len(y) == n and any(a <= k <= b for a, b in R): w.stdin.write(y); m += 1
    else: w.stdin.write(x)
    k += 1
w.stdin.close(); w.wait(); print(k, 'images,', m, 'remplacées')
