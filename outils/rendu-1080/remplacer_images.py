"""Copie la vidéo A en remplaçant les images [a, b] par celles de la vidéo B (même taille, même nombre d'images).
Usage : python3 remplacer_images.py A.mp4 B.mp4 a b sortie.mp4"""
import sys, subprocess
A, B, a, b, S = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4]), sys.argv[5]
W, H = 1080, 1920; n = W * H * 3
ra = subprocess.Popen(['ffmpeg', '-v', 'error', '-i', A, '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], stdout=subprocess.PIPE)
rb = subprocess.Popen(['ffmpeg', '-v', 'error', '-i', B, '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], stdout=subprocess.PIPE)
w = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', '30', '-i', '-',
                      '-c:v', 'libx264', '-crf', '12', '-preset', 'veryfast', '-pix_fmt', 'yuv420p', S], stdin=subprocess.PIPE)
k = 0
while True:
    x = ra.stdout.read(n); y = rb.stdout.read(n)
    if len(x) < n: break
    w.stdin.write(y if a <= k <= b and len(y) == n else x); k += 1
w.stdin.close(); w.wait(); print(k, 'images, remplacées', a, '-', b)
