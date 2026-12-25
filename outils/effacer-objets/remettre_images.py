"""remettre_images.py base.mp4 sortie.mp4 image_debut:dossier ... : remplace des images de base par les PNG."""
import sys, os, cv2, subprocess
src, out = sys.argv[1:3]; rep = {}
for a in sys.argv[3:]:
    n, d = a.split(':')
    for f in sorted(os.listdir(d)):
        if f.endswith('.png') and f[:-4].isdigit(): rep[int(n)+int(f[:-4])] = f'{d}/{f}'
c = cv2.VideoCapture(src); W, H = int(c.get(3)), int(c.get(4))
p = subprocess.Popen(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','bgr24','-s',f'{W}x{H}','-r','30','-i','-','-c:v','libx264','-qp','0','-preset','ultrafast','-pix_fmt','yuv444p',out], stdin=subprocess.PIPE)
i = k = 0
while True:
    ok, f = c.read()
    if not ok: break
    if i in rep: f = cv2.imread(rep[i]); k += 1
    p.stdin.write(f.tobytes()); i += 1
p.stdin.close(); p.wait(); print(out, i, 'images,', k, 'remplacées')
