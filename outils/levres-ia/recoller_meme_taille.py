"""Recolle les bouches MuseTalk dans la base, quand MuseTalk a travaillé à la taille de la base (ex. 720x1280), avant l'IA de netteté.
Usage : python3 recoller_meme_taille.py <base.mp4> <travaux.json> <sortie.mp4> [--debut K0]
travaux.json : [[plan_<a>_<b>_360.mp4, voix, sortie_musetalk], ...] ; a, b = images de la vidéo d'origine (la base commence à K0).
Même logique que recoller_levres.py : seule la zone changée par MuseTalk (plus grande tache, élargie, bord adouci), fondu de 4 images,
grain d'origine remis là où la forme ne change pas. Sortie sans perte."""
import sys,json,re,subprocess,argparse,numpy as np
from scipy import ndimage as nd
p=argparse.ArgumentParser();p.add_argument('base');p.add_argument('trav');p.add_argument('sortie');p.add_argument('--debut',type=int,default=0);A=p.parse_args()
tr=json.load(open(A.trav))
def taille(v):
    o=subprocess.run(['ffprobe','-v','error','-select_streams','v:0','-show_entries','stream=width,height','-of','csv=p=0',v],capture_output=True,text=True).stdout.strip().split(',')
    return int(o[0]),int(o[1])
def flux(v,W,H):
    q=subprocess.Popen(['ffmpeg','-v','error','-i',v,'-f','rawvideo','-pix_fmt','rgb24','-'],stdout=subprocess.PIPE)
    while True:
        x=q.stdout.read(W*H*3)
        if len(x)<W*H*3:break
        yield np.frombuffer(x,np.uint8).reshape(H,W,3)
def texture(fr,u,M):
    ys,xs=np.nonzero(M[...,0]>0.01);y0,y1,x0,x1=max(0,ys.min()-20),ys.max()+20,max(0,xs.min()-20),xs.max()+20
    f=fr[y0:y1,x0:x1].astype(np.float32);g=u[y0:y1,x0:x1].astype(np.float32)
    lf=nd.gaussian_filter(f,(3,3,0));lg=nd.gaussian_filter(g,(3,3,0))
    w=nd.gaussian_filter(np.clip(1-(np.abs(lf-lg).max(-1)-9)/16,0,1),2)[...,None]
    o=u.astype(np.float32).copy();o[y0:y1,x0:x1]=g+w*((f-lf)-(g-lg));return o
W,H=taille(A.base);debut={}
for vin,_,vout,*_ in tr:
    a,b=map(int,re.search(r'_(\d+)_(\d+)_360\.mp4$',vin).groups());debut[a]=(a,b,vin,vout)
w=subprocess.Popen(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}','-r','30','-i','-','-c:v','libx264','-qp','0','-preset','ultrafast','-pix_fmt','yuv444p',A.sortie],stdin=subprocess.PIPE)
cur=None;nb=0
for i,fr in enumerate(flux(A.base,W,H)):
    t=A.debut+i
    if t in debut:a,b,vin,vout=debut[t];cur=(a,b,list(flux(vin,W,H)),list(flux(vout,W,H)))
    if cur and cur[0]<=t<=cur[1]:
        a,b,IN,MT=cur;k=t-a;n=min(len(IN),len(MT))
        if k<n:
            d=np.abs(MT[k].astype(np.int16)-IN[k].astype(np.int16)).max(-1)>6
            d=nd.binary_closing(d,iterations=4);lab,c=nd.label(d)
            if c:sz=nd.sum(d,lab,range(1,c+1));d=lab==(np.argmax(sz)+1)
            if d.sum()>=40:
                m=nd.binary_dilation(d,iterations=10).astype(np.float32);pf=min(1,(k+1)/4,(n-k)/4)
                M=(nd.gaussian_filter(m,6)*pf)[...,None]
                fr=np.clip(fr.astype(np.float32)*(1-M)+texture(fr,MT[k],M)*M,0,255).astype(np.uint8);nb+=1
        if t==b:cur=None
    w.stdin.write(np.ascontiguousarray(fr).tobytes())
w.stdin.close();w.wait();print('écrit',A.sortie,';',nb,'images avec bouche MuseTalk')
