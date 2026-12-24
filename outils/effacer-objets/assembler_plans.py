"""assembler.py NN plan... : recolle les plans nettoyés (out/<plan>/) dans NN/base.mp4 (sans perte).
L'original est gardé dans NN/base_noel.mp4 et sert toujours de point de départ."""
import sys, os, json, subprocess, shutil, glob, numpy as np, cv2
k = sys.argv[1]; d = f'../{k}'
if not os.path.exists(d+'/base_noel.mp4'): shutil.copy(d+'/base.mp4', d+'/base_noel.mp4')
cfg = {}
for f in glob.glob('p*.json') + glob.glob('essai*.json'): cfg.update(json.load(open(f)))
rep = {}
for nom in sys.argv[2:]:
    a, b = cfg[nom]['images']
    for i in range(b-a+1): rep[a+i] = f'out/{nom}/{i:05d}.png'
W, H, fps = 720, 1280, subprocess.check_output(['ffprobe','-v','error','-select_streams','v','-show_entries','stream=r_frame_rate','-of','csv=p=0', d+'/base_noel.mp4']).decode().strip()
r = subprocess.Popen(['ffmpeg','-v','error','-i',d+'/base_noel.mp4','-f','rawvideo','-pix_fmt','bgr24','-'], stdout=subprocess.PIPE)
w = subprocess.Popen(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','bgr24','-s',f'{W}x{H}','-r',fps,'-i','-','-c:v','libx264','-qp','0','-preset','ultrafast','-pix_fmt','yuv444p',d+'/base.mp4'], stdin=subprocess.PIPE)
i = 0
while True:
    b = r.stdout.read(W*H*3)
    if len(b) < W*H*3: break
    w.stdin.write(cv2.imread(rep[i]).tobytes() if i in rep else b); i += 1
w.stdin.close(); w.wait(); print(k, i, 'images,', len(rep), 'remplacées')
