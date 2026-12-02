"""Efface les sous-titres blancs à contour d'un clip 1080 (sortie de l'IA) : repérage de l'effaceur + LaMa, lettres seules.
Usage : effacer_clip.py entree.mp4 sortie.mkv nb_images y0 y1 [apercu.jpg]"""
import sys, os, subprocess, numpy as np, cv2, torch
sys.path.insert(0,os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','effaceur'))
from effacer import Detecteur
torch.set_num_threads(os.cpu_count())
ent,sor,N,y0,y1=sys.argv[1],sys.argv[2],int(sys.argv[3]),int(sys.argv[4]),int(sys.argv[5]); ap=sys.argv[6] if len(sys.argv)>6 else None
raw=subprocess.run(['ffmpeg','-v','error','-i',ent,'-frames:v',str(N),'-f','rawvideo','-pix_fmt','rgb24','-'],capture_output=True).stdout
X=np.frombuffer(raw,np.uint8).reshape(-1,1920,1080,3).copy(); n=len(X); print('images',n)
det=Detecteur(1080,1920)
M=np.array([det.masque(X[k],y0,y1) for k in range(n)]).astype(np.uint8)
M2=M.copy()
for k in range(n): M2[k]=np.maximum.reduce([M[max(k-1,0)],M[k],M[min(k+1,n-1)]])   # images voisines : rien ne reste en cas de fondu
M2=np.array([cv2.dilate(m,np.ones((5,5),np.uint8)) for m in M2])
lama=torch.jit.load(os.path.expanduser('~/.cache/effaceur/big-lama.pt'),map_location='cpu').eval()
pad=80; Y=X.copy(); vides=0
for k in range(n):
    m=M2[k]>0
    if not m.any(): vides+=1; continue
    ys,xs=np.where(m); a,b=max(0,ys.min()-pad),min(1920,ys.max()+1+pad); c,d=max(0,xs.min()-pad),min(1080,xs.max()+1+pad)
    C=X[k,a:b,c:d]; mm=m[a:b,c:d]; h,w=mm.shape; hp,wp=(h+7)//8*8,(w+7)//8*8
    xin=np.pad(C,((0,hp-h),(0,wp-w),(0,0)),mode='symmetric'); mp=np.pad(mm.astype(np.float32),((0,hp-h),(0,wp-w)))
    with torch.inference_mode(): r=lama(torch.from_numpy(xin).permute(2,0,1)[None].float()/255,torch.from_numpy(mp)[None,None])
    r=(r.clamp(0,1)*255).byte()[0].permute(1,2,0).numpy()[:h,:w]
    al=cv2.GaussianBlur(mm.astype(np.float32),(5,5),0); al=np.maximum(al,mm*1.0)[...,None]
    Y[k,a:b,c:d]=(r*al+C*(1-al)).astype(np.uint8)
print('images sans texte repéré :',vides,'| texte repéré sur',n-vides)
w=subprocess.Popen(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s','1080x1920','-r','30','-i','-','-c:v','ffv1','-pix_fmt','bgr0',sor],stdin=subprocess.PIPE)
w.stdin.write(Y.tobytes()); w.stdin.close(); w.wait()
np.save(sor.replace('.mkv','_masque.npy'),np.packbits(M2>0,axis=-1))
if ap:
    ks=np.linspace(0,n-1,6).astype(int)
    t=[]
    for k in ks:
        o=X[k,y0-60:y1+60].copy(); o[M2[k,y0-60:y1+60]>0]=(o[M2[k,y0-60:y1+60]>0]*0.4+np.array([255,0,0])*0.6).astype(np.uint8)
        t.append(np.hstack([o,Y[k,y0-60:y1+60]]))
    cv2.imwrite(ap,cv2.cvtColor(cv2.resize(np.vstack(t),None,fx=0.5,fy=0.5),cv2.COLOR_RGB2BGR))
