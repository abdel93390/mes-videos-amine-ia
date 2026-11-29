"""Remplace l'étiquette du flacon concurrent par celle du produit de l'élève, image par image, en gardant le flacon dans la main.
Lancer avec l'environnement de l'IA (OpenCV) : ~/.cache/sr/env/bin/pip install opencv-python-headless scipy (une fois par session).
Usage : ~/.cache/sr/env/bin/python etiquette_flacon.py <base.mp4> <sortie.mp4> --images 14230-14309 --ref 14270 \
          --coins-ref 150,530,905,1640 --photo produit/img1.png --coins-photo 205,400,688,1035 \
          [--source src_origine.mp4 --ia] [--sans-y 1370-1470]
- base.mp4 : la vidéo où écrire (ex. base 1080) ; les images hors de --images sont recopiées telles quelles.
- --source : vidéo d'où prendre les images d'origine du plan (ex. 360x640 si la base a déjà une photo à cet endroit) ; --ia : les agrandir avec outils/ia-nettete.
- --coins-ref : rectangle de l'étiquette d'origine sur l'image --ref (coordonnées de la base) ; --coins-photo : rectangle de l'étiquette sur la photo du produit.
  Les repérer sur une grille (voir JOURNAL.md). --sans-y : lignes à ignorer pour le suivi (sous-titres d'origine dans l'étiquette).
Méthode : suivi de l'étiquette par points SIFT + homographie (RANSAC), photo déformée sur l'étiquette, doigts gardés par-dessus (couleur peau),
rose de la photo ramené à la couleur de la scène, ombres de la scène gardées (luminance floue), bord adouci."""
import sys,os,argparse,subprocess,json,numpy as np,cv2
from PIL import Image
p=argparse.ArgumentParser();p.add_argument('base');p.add_argument('sortie');p.add_argument('--images',required=True);p.add_argument('--ref',type=int,required=True)
p.add_argument('--coins-ref',required=True);p.add_argument('--photo',required=True);p.add_argument('--coins-photo',required=True);p.add_argument('--source');p.add_argument('--ia',action='store_true');p.add_argument('--sans-y',default='')
A=p.parse_args();a0,b0=map(int,A.images.split('-'))
def probe(v):
    s=json.loads(subprocess.run(['ffprobe','-v','error','-select_streams','v','-show_entries','stream=width,height,r_frame_rate','-of','json',v],capture_output=True,text=True).stdout)['streams'][0]
    n,d=map(int,s['r_frame_rate'].split('/'));return s['width'],s['height'],n/d
W,H,fps=probe(A.base)
def lire(v,a,b,w,h):
    raw=subprocess.run(['ffmpeg','-v','error','-i',v,'-vf',f"select='between(n\\,{a}\\,{b})'",'-vsync','0','-f','rawvideo','-pix_fmt','rgb24','-'],capture_output=True).stdout
    return np.frombuffer(raw,np.uint8).reshape(-1,h,w,3)
src=A.source or A.base;sw,sh_,_=probe(src);F=lire(src,a0,b0,sw,sh_)
if (sw,sh_)!=(W,H):
    if A.ia:
        sys.path.insert(0,os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','ia-nettete'));from sr import charge,agrandit
        m=charge('general');F=np.stack([agrandit(m,f,(W,H)) for f in F])
    else:F=np.stack([np.asarray(Image.fromarray(f).resize((W,H),Image.LANCZOS)) for f in F])
x0,y0,x1,y1=map(float,A.coins_ref.split(','));Qref=np.float32([[x0,y0],[x1,y0],[x1,y1],[x0,y1]])
x0,y0,x1,y1=map(float,A.coins_photo.split(','));Qph=np.float32([[x0,y0],[x1,y0],[x1,y1],[x0,y1]])
P=np.asarray(Image.open(A.photo).convert('RGB'));sift=cv2.SIFT_create(4000);g=lambda a:cv2.cvtColor(np.ascontiguousarray(a),cv2.COLOR_RGB2GRAY)
mref=np.zeros((H,W),np.uint8);cv2.fillConvexPoly(mref,Qref.astype(np.int32),255)
if A.sans_y:ya,yb=map(int,A.sans_y.split('-'));mref[ya:yb]=0
kr,dr=sift.detectAndCompute(g(F[A.ref-a0]),mref);bf=cv2.BFMatcher();OUT=[];faibles=[]
for t,fr in enumerate(F):
    kt,dt=sift.detectAndCompute(g(fr),None);good=[m for m,n in bf.knnMatch(dr,dt,k=2) if m.distance<0.7*n.distance]
    if len(good)<12:faibles.append(a0+t);OUT.append(fr);continue
    Hm,inl=cv2.findHomography(np.float32([kr[m.queryIdx].pt for m in good]),np.float32([kt[m.trainIdx].pt for m in good]),cv2.RANSAC,4.0)
    if Hm is None or inl.sum()<10:faibles.append(a0+t);OUT.append(fr);continue
    Q=cv2.perspectiveTransform(Qref[None],Hm)[0];lab=cv2.warpPerspective(P,cv2.getPerspectiveTransform(Qph,Q),(W,H),flags=cv2.INTER_LANCZOS4)
    msk=np.zeros((H,W),np.uint8);cv2.fillConvexPoly(msk,Q.astype(np.int32),255)
    f=fr.astype(np.float32);r,gg,b=f[...,0],f[...,1],f[...,2]
    peau=((r>140)&(r-gg>35)&(gg-b<70)&(b>60)&~((r>150)&(gg<110)&(r-gg>90))).astype(np.uint8)
    peau=cv2.dilate(cv2.morphologyEx(peau,cv2.MORPH_OPEN,np.ones((7,7),np.uint8)),np.ones((5,5),np.uint8))
    lf=lab.astype(np.float32);ins=(msk>0)&(peau==0);ro=ins&(r>120)&(r-gg>70);rn=ins&(lf[...,0]-lf[...,1]>70)
    if ro.sum()>500 and rn.sum()>500:
        gain=f[ro].mean(0)/np.maximum(lf[rn].mean(0),1);mx=lf.max(2,keepdims=True);sat=np.clip((mx-lf.min(2,keepdims=True))/np.maximum(mx,1),0,1);lf=lf*(1+(gain-1)*sat)
    L=cv2.GaussianBlur(f.mean(2),(0,0),25*W/1080);ombre=np.clip((L/np.median(L[msk>0]))**0.6,0.55,1.25)[...,None]
    # 1. silhouette de l'étiquette d'origine (rose + texte blanc dedans) : la nouvelle n'en sort jamais (flacon qui tourne = cylindre)
    zone=cv2.dilate(msk,np.ones((61,61),np.uint8))>0;rose=((r>110)&(r-gg>60)&(r-b>15)&zone).astype(np.uint8)
    rose=cv2.morphologyEx(rose,cv2.MORPH_CLOSE,np.ones((25,25),np.uint8));n_,lab_,st_,_=cv2.connectedComponentsWithStats(rose);sil=np.zeros_like(rose)
    if n_>1:
        comp=(lab_==1+int(np.argmax(st_[1:,cv2.CC_STAT_AREA]))).astype(np.uint8);cs,_=cv2.findContours(comp,cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_SIMPLE)
        cv2.fillPoly(sil,[cv2.convexHull(max(cs,key=cv2.contourArea))],1)
        # 2. bas de l'étiquette d'origine blanc : prolonger vers le bas, sur la largeur du flacon, tant que c'est blanc
        ys_=np.where(sil.any(1))[0];yb=ys_.max();xs_=np.where(sil[max(0,yb-12):yb+1].any(0))[0];xl,xr=xs_.min(),xs_.max();blanc=(f.min(2)>165)&((f.max(2)-f.min(2))<60)
        for yy in range(yb+1,min(H,int(Q[:,1].max())+10)):
            if blanc[yy,xl:xr+1].mean()<0.55:break
            sil[yy,xl:xr+1]=1
        sil=cv2.erode(sil,np.ones((3,3),np.uint8))
        # 3. vrais doigts seulement : morceaux de peau qui viennent de l'extérieur (les petits logos rouges de l'étiquette ne comptent pas)
        dehors=cv2.dilate(sil,np.ones((9,9),np.uint8))==0;nn,lb,_,_=cv2.connectedComponentsWithStats(peau)
        garde=np.zeros(nn,bool);garde[np.unique(lb[dehors&(peau>0)])]=True;garde[0]=False;peau=garde[lb].astype(np.uint8)
    else:sil=np.ones_like(rose)
    al=cv2.GaussianBlur(((msk/255.0)*sil*(1-peau)).astype(np.float32),(0,0),1.5)[...,None]
    OUT.append(np.clip(f*(1-al)+np.clip(lf*ombre,0,255)*al,0,255).astype(np.uint8))
wr=subprocess.Popen(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}','-r',str(fps),'-i','-','-i',A.base,'-map','0:v','-map','1:a?','-c:v','libx264','-crf','12','-preset','veryfast','-pix_fmt','yuv420p','-c:a','copy',A.sortie],stdin=subprocess.PIPE)
rd=subprocess.Popen(['ffmpeg','-v','error','-i',A.base,'-f','rawvideo','-pix_fmt','rgb24','-'],stdout=subprocess.PIPE);n=0;fs=W*H*3
while len(raw:=rd.stdout.read(fs))==fs:
    wr.stdin.write(OUT[n-a0].tobytes() if a0<=n<=b0 else raw);n+=1
wr.stdin.close();wr.wait();print(f"écrit : {A.sortie} ; images {a0}-{b0} traitées"+(f" ; suivi trop faible (gardées telles quelles) : {faibles}" if faibles else ""))
