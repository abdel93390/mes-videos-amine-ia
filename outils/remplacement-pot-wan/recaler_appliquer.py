"""eff.mkv (temps de l'IA) + recal.json -> base.mkv (temps de l'original, L images) + base360.mp4 (pour le suivi du pot)"""
import sys, json, numpy as np, subprocess
ent,rec,base,b360=sys.argv[1:5]
idx=json.load(open(rec))['index']
raw=subprocess.run(['ffmpeg','-v','error','-i',ent,'-f','rawvideo','-pix_fmt','rgb24','-'],capture_output=True).stdout
X=np.frombuffer(raw,np.uint8).reshape(-1,1920,1080,3)
Y=X[idx]
w=subprocess.Popen(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s','1080x1920','-r','30','-i','-','-c:v','ffv1','-pix_fmt','bgr0',base],stdin=subprocess.PIPE); w.stdin.write(Y.tobytes()); w.stdin.close(); w.wait()
subprocess.run(['ffmpeg','-v','error','-y','-i',base,'-vf','scale=360:640:flags=area','-c:v','libx264','-crf','10','-pix_fmt','yuv420p',b360],check=True)
print('écrit',base,len(Y),'images')
