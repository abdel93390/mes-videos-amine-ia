"""Remplace les images a..b de la vidéo par celles d'un clip (même taille). Usage : python3 inserer_clip.py entree.mp4 clip.mp4 a b sortie.mp4"""
import sys, subprocess
E, C, a, b, S = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4]), sys.argv[5]; W, H = 1080, 1920; n = W * H * 3
re = subprocess.Popen(['ffmpeg', '-v', 'error', '-i', E, '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], stdout=subprocess.PIPE)
rc = subprocess.Popen(['ffmpeg', '-v', 'error', '-i', C, '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], stdout=subprocess.PIPE)
w = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', '30', '-i', '-',
                      '-c:v', 'libx264', '-crf', '12', '-preset', 'veryfast', '-pix_fmt', 'yuv420p', S], stdin=subprocess.PIPE)
k = 0; last = None; m = 0
while True:
    x = re.stdout.read(n)
    if len(x) < n: break
    if a <= k <= b:
        y = rc.stdout.read(n)
        if len(y) == n: last = y
        x = last or x; m += 1
    w.stdin.write(x); k += 1
w.stdin.close(); w.wait(); print(k, 'images,', m, 'remplacées par le clip')
