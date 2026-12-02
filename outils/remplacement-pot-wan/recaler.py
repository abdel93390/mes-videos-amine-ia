"""Recalage dans le temps d'un clip refait par l'IA (Wan) sur la source : pour chaque image attendue t (source a0+t),
l'image de l'IA qui montre le même instant, plan par plan (jamais d'image prise dans un autre plan).
Usage : recaler.py ia.mp4 a0 L sortie.json"""
import os, sys, json, numpy as np, cv2, subprocess
vid,a0,L,out=sys.argv[1],int(sys.argv[2]),int(sys.argv[3]),sys.argv[4]
F=np.load(os.environ['SOURCE_NPY'])
raw=subprocess.run(['ffmpeg','-v','error','-i',vid,'-vf','scale=90:160:flags=area','-f','rawvideo','-pix_fmt','gray','-'],capture_output=True).stdout
W=np.frombuffer(raw,np.uint8).reshape(-1,160,90).astype(np.float32)[:L]
S=np.array([cv2.resize(cv2.cvtColor(f,cv2.COLOR_BGR2GRAY),(90,160),interpolation=cv2.INTER_AREA) for f in F[a0:a0+L]]).astype(np.float32)
m=np.ones((160,90),bool); m[110:]=False
ds=[np.abs(S[t]-S[t-1]).mean() for t in range(1,L)]; dw=[np.abs(W[i]-W[i-1]).mean() for i in range(1,len(W))]
nb=lambda t:max(ds[t-2] if t>=2 else 0, ds[t] if t<len(ds) else 0)
cs=[t for t in range(1,L) if ds[t-1]>25 and ds[t-1]>2*nb(t)]   # coupure franche = pic isolé (un mouvement rapide dure plusieurs images)
# coupures de l'IA : les plus fortes, chacune près d'une coupure de la source
cw=[]
for c in cs:
    cand=range(max(1,c-6),min(len(W),c+7)); cw.append(max(cand,key=lambda i:dw[i-1]))
print("cs",cs,"cw",cw)
plans_s=list(zip([0]+cs,cs+[L])); plans_w=list(zip([0]+cw,cw+[len(W)]))
idx=np.zeros(L,int); info=[]
for (s0,s1),(w0,w1) in zip(plans_s,plans_w):
    # image source vue par chaque image IA du plan (dans le même plan)
    J=[]
    for i in range(w0,w1):
        e=[np.abs(W[i]-S[t])[m].mean() for t in range(s0,s1)]; J.append(s0+int(np.argmin(e)))
    I=np.arange(w0,w1); J=np.array(J,float)
    if len(I)>=6 and np.ptp(J)>3:
        b,a=np.polyfit(I,J,1)      # J = a + b*i
        if not (0.8<b<1.25): b,a=1.0,float(np.median(J-I))
    else: b,a=1.0,float(np.median(J-I))
    for t in range(s0,s1): idx[t]=int(np.clip(round((t-a)/b),w0,w1-1))
    info.append(dict(source=[s0,s1-1],ia=[w0,w1-1],pente=round(b,3),depart=round(a-w0*b+ (w0*b) - s0 + 0,2) if False else round(a+b*w0-s0,2)))
json.dump(dict(index=idx.tolist(),plans=info),open(out,'w'))
print('coupures source',cs,'| IA',cw)
for p in info: print(p)
print('index:',idx.tolist())
