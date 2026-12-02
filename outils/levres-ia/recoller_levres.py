"""Recolle les bouches MuseTalk (déjà passées dans l'IA de netteté + couleurs de la vidéo) dans la vidéo 1080.
Usage : python3 recoller_levres.py <base_1080.mp4> <travaux.json> <levres_1080.mp4> <sortie.mp4>
  travaux.json : [[plan_360 (nom ..._<début>_<fin>_360.mp4), voix, sortie_musetalk], ...] dans l'ordre de la vidéo ;
  levres_1080.mp4 : les sorties MuseTalk mises bout à bout, agrandies en 1080x1920 et étalonnées comme la base.
- Seule la zone où MuseTalk a changé l'image est recollée (plus grande tache, élargie, bord adouci), fondu de 4 images en début/fin de passage.
- Texture : MuseTalk lisse la barbe et la peau autour de la bouche. On remet le grain d'origine là où la forme ne change pas
  (écart lissé < 9 niveaux, puis dégradé jusqu'à 25), et on garde la bouche MuseTalk là où elle change vraiment (essai MB1470 du 29/11/2026)."""
import sys,json,re,subprocess,numpy as np
from scipy import ndimage as nd
base,trav,lev,sortie=sys.argv[1:5];tr=json.load(open(trav))
def flux(v,W,H):
    q=subprocess.Popen(['ffmpeg','-v','error','-i',v,'-f','rawvideo','-pix_fmt','rgb24','-'],stdout=subprocess.PIPE)
    while True:
        x=q.stdout.read(W*H*3)
        if len(x)<W*H*3:break
        yield np.frombuffer(x,np.uint8).reshape(H,W,3)
def texture(fr,u,M):
    ys,xs=np.nonzero(M[...,0]>0.01);y0,y1,x0,x1=max(0,ys.min()-20),ys.max()+20,max(0,xs.min()-20),xs.max()+20
    f=fr[y0:y1,x0:x1].astype(np.float32);g=u[y0:y1,x0:x1].astype(np.float32)
    lf=nd.gaussian_filter(f,(4,4,0));lg=nd.gaussian_filter(g,(4,4,0))
    w=nd.gaussian_filter(np.clip(1-(np.abs(lf-lg).max(-1)-9)/16,0,1),3)[...,None]
    o=u.astype(np.float32).copy();o[y0:y1,x0:x1]=g+w*((f-lf)-(g-lg));return o
debut={}
for vin,_,vout,*_ in tr:
    a,b=map(int,re.search(r'_(\d+)_(\d+)_360\.mp4$',vin).groups());debut[a]=(a,b,vin,vout)
up=flux(lev,1080,1920);cur=None;nb=0
w=subprocess.Popen(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s','1080x1920','-r','30','-i','-','-c:v','libx264','-crf','12','-preset','veryfast','-pix_fmt','yuv420p',sortie],stdin=subprocess.PIPE)
for t,fr in enumerate(flux(base,1080,1920)):
    if t in debut:a,b,vin,vout=debut[t];cur=(a,b,list(flux(vin,360,640)),list(flux(vout,360,640)))
    if cur and cur[0]<=t<=cur[1]:
        a,b,IN,MT=cur;i=t-a;n=len(IN);u=next(up)
        if i<n:
            d=np.abs(MT[i].astype(np.int16)-IN[i].astype(np.int16)).max(-1)>6
            d=nd.binary_closing(d,iterations=3);lab,k=nd.label(d)
            if k:sz=nd.sum(d,lab,range(1,k+1));d=lab==(np.argmax(sz)+1)
            if d.sum()>=20:
                m=nd.binary_dilation(d,iterations=6).astype(np.float32);p=min(1,(i+1)/4,(n-i)/4)
                M=(nd.gaussian_filter(np.kron(m,np.ones((3,3),np.float32)),6)*p)[...,None]
                fr=np.clip(fr.astype(np.float32)*(1-M)+texture(fr,u,M)*M,0,255).astype(np.uint8);nb+=1
        if t==b:cur=None
    w.stdin.write(fr.tobytes())
w.stdin.close();w.wait();print('écrit',sortie,';',nb,'images avec bouche MuseTalk')
