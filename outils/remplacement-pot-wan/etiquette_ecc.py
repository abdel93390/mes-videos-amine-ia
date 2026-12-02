"""Rend stable la position de l'étiquette (un pot par plan) : coins repérés par pots_v3 (--quads), puis suivi ECC du pot
à partir d'une image de référence (coins les plus « typiques » du plan), puis lissage. Écrit une config en mode « cles ».
Usage : etiquette_ecc.py base.mkv quads.json config.json sortie.json"""
import sys, json, subprocess, numpy as np, cv2
base,qj,cj,out=sys.argv[1:5]
C=json.load(open(cj)); D={int(k):np.array(v,float) for k,v in json.load(open(qj)).items()}
raw=subprocess.run(['ffmpeg','-v','error','-i',base,'-vf','scale=540:960:flags=area','-f','rawvideo','-pix_fmt','gray','-'],capture_output=True).stdout
G=[cv2.GaussianBlur(g.astype(np.float32),(5,5),0) for g in np.frombuffer(raw,np.uint8).reshape(-1,960,540)]
crit=(cv2.TERM_CRITERIA_EPS|cv2.TERM_CRITERIA_COUNT,300,1e-7); s=1.5
def lisse(N):
    k=np.array([-2,3,6,7,6,3,-2])/21.0
    if len(N)<7: return N
    P=np.concatenate([2*N[:1]-N[3:0:-1],N,2*N[-1:]-N[-2:-5:-1]]); S=np.zeros_like(N)
    for j in range(7): S+=k[j]*P[j:j+len(N)]
    return S
for pl in C['plans']:
    if pl.get('mode','un') not in ('un','cles') or pl.get('ecc') is False: continue
    a,b=pl['images']; ks=[k for k in range(a,b+1) if k in D and len(D[k])]
    if len(ks)<3: print('plan',a,b,': trop peu de coins'); continue
    Q={k:D[k][0] for k in ks}
    ar=np.array([cv2.contourArea(Q[k].astype(np.float32)) for k in ks]); med=np.median(ar)
    ref=ks[int(np.argmin(np.abs(ar-med)+0.002*med*np.abs(np.array(ks)-(a+b)/2)))]
    qr=Q[ref]*s; h=np.linalg.norm(qr[3]-qr[0]); up=(qr[0]-qr[3])/max(h,1)
    poly=np.array([qr[0]+up*h*pl.get('haut',0.5),qr[1]+up*h*pl.get('haut',0.5),qr[1]+(qr[2]-qr[1])*0.65,qr[0]+(qr[3]-qr[0])*0.65])
    x0,y0=np.floor(poly.min(0)+3).astype(int); x1,y1=np.ceil(poly.max(0)-3).astype(int); x0,y0=max(x0,0),max(y0,0); x1,y1=min(x1,540),min(y1,960)
    T=G[ref][y0:y1,x0:x1].copy(); Sh=np.array([[1,0,x0],[0,1,y0],[0,0,1]],np.float32)
    H={ref:np.eye(3,dtype=np.float32)}; cc={ref:1.0}
    for rng in (range(ref+1,b+1),range(ref-1,a-1,-1)):
        prev=ref
        for i in rng:
            W=(H[prev]@Sh).astype(np.float32)
            try: r,W=cv2.findTransformECC(T,G[i],W,cv2.MOTION_HOMOGRAPHY,crit,None,5)
            except cv2.error: r=-1
            cc[i]=r
            if r>=0.85: H[i]=(W@np.linalg.inv(Sh)).astype(np.float32); prev=i
            else: H[i]=None
    N=[];src=[]
    for i in range(a,b+1):
        if H.get(i) is not None: N.append(cv2.perspectiveTransform(qr.reshape(-1,1,2).astype(np.float32),H[i]).reshape(4,2)/s); src.append('ecc')
        else:
            near=min(ks,key=lambda k:abs(k-i)); N.append(Q[near]); src.append('rep')
    N=lisse(np.array(N))
    pl['mode']='cles'; pl['cles']=[[a+j,N[j].tolist()] for j in range(len(N))]
    print(f"plan {a}-{b}: référence {ref}, suivi ECC sur {src.count('ecc')}/{len(src)} images, corrélation min {min(v for v in cc.values()):.2f}")
json.dump(C,open(out,'w'))
