"""Texte d'origine écrit sur un objet qui BOUGE (feuille tendue, panneau, carton) : le remplace par un texte français qui suit l'objet.
Usage : python3 texte_suivi.py <base.mp4> <première image> <dernière image> <sortie.mp4> --ref K --ligne x1,y1,x2,y2 --texte "TENSION ARTÉRIELLE"
  --ref : image où le texte est net ; --ligne : ligne de base du texte d'origine sur cette image (pixels de la base, gauche puis droite) ;
  [--couleur-texte bleu|noir] [--police DMSans.ttf] [--graisse 800]
Méthode : titre refait une fois sur l'image de référence (fond de l'objet recalculé en plan, texte de même hauteur et même angle,
couleur prise sur les lettres d'origine), puis posé sur chaque image avec le mouvement de l'objet : points SIFT sur l'objet clair
(plus grande zone claire et peu colorée), suivi aussi d'image en image, affinage ECC, choix de la meilleure ressemblance ;
même lumière que l'image, petit flou de bougé (0,4 fois le déplacement).
Sorties : <sortie.mp4> (les images du plan, corrigées, à donner à rendu-1080/finir_karaoke.py --inserer <sortie.mp4>:<sortie.json>),
<sortie.json> (numéros d'image) et <sortie>_controle.jpg (avant | après). Vérifier surtout le début et la fin du plan (bougé).
Testé sur MYBEET 1435027404874910 (28-29/11/2026) : feuille « POMIAR CIŚNIENIA » tendue par le médecin, 58 images, 3 min."""
import sys,os,json,argparse,subprocess,numpy as np,cv2
from PIL import Image,ImageDraw
sys.path.insert(0,'/home/user/amine-monteur-video-ia/amine/scripts');from common import police
P=argparse.ArgumentParser();P.add_argument('base');P.add_argument('a',type=int);P.add_argument('b',type=int);P.add_argument('sortie')
P.add_argument('--ref',type=int,required=True);P.add_argument('--ligne',required=True);P.add_argument('--texte',required=True)
P.add_argument('--police',default='DMSans.ttf');P.add_argument('--graisse',type=int,default=800);A=P.parse_args()
A0=A.a;REF=A.ref;TXT=A.texte
w_,h_=map(int,subprocess.run(['ffprobe','-v','error','-select_streams','v','-show_entries','stream=width,height','-of','csv=p=0',A.base],capture_output=True,text=True).stdout.strip().split(','))
p_=subprocess.run(['ffmpeg','-v','error','-i',A.base,'-vf',f'select=between(n\\,{A.a}\\,{A.b})','-vsync','0','-f','rawvideo','-pix_fmt','rgb24','-'],capture_output=True).stdout
F=np.frombuffer(p_,np.uint8).reshape(-1,h_,w_,3);N=len(F);H,W=h_,w_
ref=F[REF-A0].astype(np.float32)
x1_,y1_,x2_,y2_=map(float,A.ligne.split(','));ox,oy=int(max(0,min(x1_,x2_)-60)),int(max(0,min(y1_,y2_)-120))
B1,B2=np.array([x1_-ox,y1_-oy]),np.array([x2_-ox,y2_-oy]);d=(B2-B1)/np.linalg.norm(B2-B1);up=np.array([d[1],-d[0]])
if up[1]>0:up=-up
z=ref[oy:oy+int(abs(y2_-y1_))+200,ox:ox+int(abs(x2_-x1_))+120];bl=(np.abs(z[...,2]-z[...,0])>-1)&(z.mean(2)<160)
ys,xs=np.nonzero(bl);P=np.stack([xs,ys],1).astype(np.float32);s=(P-B1)@up;t=(P-B1)@d
sel=(s>-4)&(s<26)&(t>-8)&(t<np.linalg.norm(B2-B1)+8);T=P[sel]
(cx,cy),(rw,rh),ang=cv2.minAreaRect(T)
if rw<rh:rw,rh=rh,rw;ang+=90
if ang>45:ang-=180
print('titre : centre',cx+ox,cy+oy,'taille',rw,rh,'angle',ang,len(T),'pixels')
col=np.array([z[int(y),int(x)] for x,y in T]);lum=col.mean(1);bleu=col[lum<=np.percentile(lum,25)].mean(0)
# 2. zone redressée : rotation autour du centre du titre
C=(cx+ox,cy+oy);M=cv2.getRotationMatrix2D(C,ang,1.0);Mi=cv2.invertAffineTransform(M)
rot=cv2.warpAffine(ref,M,(W,H),flags=cv2.INTER_CUBIC)
mx,my=10,7;x0,x1=int(C[0]-rw/2-mx),int(C[0]+rw/2+mx);y0,y1=int(C[1]-rh/2-my),int(C[1]+rh/2+my)
# fond du papier : plan fitté sur un anneau autour de la boîte (sans le bleu)
R=rot[y0-12:y1+12,x0-14:x1+14];yy,xx=np.mgrid[0:R.shape[0],0:R.shape[1]]
ann=np.ones(R.shape[:2],bool);ann[12:-12,14:-14]=False;ok=ann&~((R[...,2]>R[...,0]+20)&(R.mean(2)<200))
Aa=np.stack([xx[ok],yy[ok],np.ones(ok.sum())],1);fond=np.zeros_like(R)
for c in range(3):
    k,_,_,_=np.linalg.lstsq(Aa,R[...,c][ok],rcond=None);fond[...,c]=k[0]*xx+k[1]*yy+k[2]
fond+=np.random.default_rng(0).normal(0,1.2,fond.shape)
patch=rot.copy();patch[y0-12:y1+12,x0-14:x1+14][12:-12,14:-14]=fond[12:-12,14:-14]
# texte : même hauteur de capitales, serré à la largeur disponible (feuille), centré sur le titre d'origine
cap=rh*0.92;taille=int(round(cap/0.72));f=police(taille,A.graisse,A.police)
lw=f.getlength(TXT);lmax=rw*1.22;sx=min(1.0,lmax/lw)
im=Image.new('L',(int(lw)+20,taille*2),0);ImageDraw.Draw(im).text((10,taille),TXT,font=f,fill=255,anchor='lm')
im=im.resize((max(1,int(im.width*sx)),im.height),Image.LANCZOS);a=np.asarray(im,np.float32)/255
ty,tx=int(C[1]-a.shape[0]/2),int(C[0]-a.shape[1]/2);reg=patch[ty:ty+a.shape[0],tx:tx+a.shape[1]]
reg[:]=reg*(1-a[...,None])+bleu*a[...,None]
print('texte',TXT,'taille',taille,'serrage',round(sx,2),'bleu',bleu.round())
zone=np.zeros((H,W),np.float32);zone[y0:y1,min(x0,tx):max(x1,tx+a.shape[1])]=1
patch=cv2.warpAffine(patch,Mi,(W,H),flags=cv2.INTER_CUBIC);zone=cv2.warpAffine(zone,Mi,(W,H),flags=cv2.INTER_LINEAR)
zone=cv2.GaussianBlur(zone,(0,0),1.5)
# 3. suivi de la feuille : SIFT sur la feuille de référence -> chaque image
# masque = la feuille seule (grande zone blanche peu colorée), sinon le décor immobile l'emporte et le titre reste sur place
lum=ref.mean(2);sat=ref.max(2)-ref.min(2);blanc=((lum>165)&(sat<60)).astype(np.uint8)
blanc=cv2.morphologyEx(blanc,cv2.MORPH_CLOSE,np.ones((15,15),np.uint8))
n_,lab,st,_=cv2.connectedComponentsWithStats(blanc);j=int(np.argmax(st[1:,cv2.CC_STAT_AREA]))+1
mk=cv2.erode((lab==j).astype(np.uint8)*255,np.ones((9,9),np.uint8));print('feuille',st[j])
sift=cv2.SIFT_create(3000);g=lambda x:cv2.cvtColor(x.astype(np.uint8),cv2.COLOR_RGB2GRAY)
kr,dr=sift.detectAndCompute(g(ref),mk);bf=cv2.BFMatcher()
ann_ref=(cv2.dilate((zone>0.01).astype(np.uint8),np.ones((25,25)))>0)&(zone<0.01)
out=[];Hs=[];prev=None;gr_ref=cv2.GaussianBlur(g(ref).astype(np.float32),(0,0),2)
for i in range(N):
    fr=F[i].astype(np.float32)
    k2,d2=sift.detectAndCompute(g(fr),None);m=[a_ for a_,b_ in bf.knnMatch(dr,d2,k=2) if a_.distance<0.72*b_.distance]
    cand=[]
    if len(m)>=12:
        Hd,inl=cv2.findHomography(np.float32([kr[x.queryIdx].pt for x in m]),np.float32([k2[x.trainIdx].pt for x in m]),cv2.RANSAC,3.0)
        if Hd is not None and inl.sum()>=10:cand.append(Hd)
    if prev is not None:   # suivi d'image en image (bougé rapide : l'image précédente ressemble plus que la référence)
        mp=cv2.warpPerspective(mk,prev,(W,H));kp,dp=sift.detectAndCompute(g(F[i-1]),mp)
        if dp is not None and d2 is not None and len(kp)>=12:
            m2=[a_ for a_,b_ in bf.knnMatch(dp,d2,k=2) if a_.distance<0.75*b_.distance]
            if len(m2)>=12:
                Hc,inl=cv2.findHomography(np.float32([kp[x.queryIdx].pt for x in m2]),np.float32([k2[x.trainIdx].pt for x in m2]),cv2.RANSAC,3.0)
                if Hc is not None and inl.sum()>=10:cand.append(Hc@prev)
        cand.append(prev)
    best=None
    for Hx in cand:   # affinage ECC (sous-pixel) puis choix de la meilleure ressemblance sur la feuille
        try:
            Hx=Hx.astype(np.float32).copy()
            _,Hx=cv2.findTransformECC(gr_ref,cv2.GaussianBlur(g(fr).astype(np.float32),(0,0),2),Hx,cv2.MOTION_HOMOGRAPHY,(cv2.TERM_CRITERIA_EPS|cv2.TERM_CRITERIA_COUNT,60,1e-4),mk,5)
        except cv2.error:pass
        wr=cv2.warpPerspective(gr_ref,Hx,(W,H));mw=cv2.warpPerspective(mk,Hx,(W,H))>0
        if mw.sum()<1000:continue
        x_=wr[mw];y_=cv2.GaussianBlur(g(fr).astype(np.float32),(0,0),2)[mw];sc=np.corrcoef(x_,y_)[0,1]
        if best is None or sc>best[0]:best=(sc,Hx.astype(np.float64))
    Hm=best[1] if best else None
    if Hm is None:out.append(F[i]);Hs.append(None);continue
    pw=cv2.warpPerspective(patch,Hm,(W,H),flags=cv2.INTER_CUBIC);zw=cv2.warpPerspective(zone,Hm,(W,H))
    aw=cv2.warpPerspective(ann_ref.astype(np.uint8),Hm,(W,H))>0
    gain=np.median(fr[aw],0)/np.maximum(np.median(cv2.warpPerspective(ref,Hm,(W,H))[aw],0),1) if aw.sum()>50 else np.ones(3)
    pw=pw*gain
    if prev is not None:   # flou de bougé : déplacement du centre du titre depuis l'image précédente
        c1=cv2.perspectiveTransform(np.float32([[C]]),Hm)[0,0];c0=cv2.perspectiveTransform(np.float32([[C]]),prev)[0,0];dv=c1-c0;L=np.linalg.norm(dv)
        L=L*0.4   # obturateur : le flou de bougé fait environ 0,4 fois le déplacement d'une image à l'autre
        if L>2:
            n=int(min(L,16));ker=np.zeros((n*2+1,n*2+1),np.float32)
            u=dv/np.linalg.norm(dv)
            for q in np.linspace(-0.5,0.5,4*n+1):ker[int(round(n+q*n*u[1])),int(round(n+q*n*u[0]))]=1
            pw=cv2.filter2D(pw,-1,ker/ker.sum())
    r=fr*(1-zw[...,None])+pw*zw[...,None];out.append(np.clip(r,0,255).astype(np.uint8));Hs.append(round(float(best[0]),3));prev=Hm
print('correspondances par image :',Hs)
p=subprocess.Popen(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}','-r','30','-i','-','-c:v','libx264','-crf','12','-preset','medium','-pix_fmt','yuv420p',A.sortie],stdin=subprocess.PIPE)
for o in out:p.stdin.write(o.tobytes())
p.stdin.close();p.wait();json.dump(list(range(A0,A0+N)),open(os.path.splitext(A.sortie)[0]+'.json','w'))
cy_,cx_=int(C[1]),int(C[0]);Y0_,X0_=max(0,cy_-250),max(0,cx_-320);sh=[np.hstack([F[i][Y0_:Y0_+500,X0_:X0_+640],out[i][Y0_:Y0_+500,X0_:X0_+640]]) for i in np.linspace(0,N-1,8).astype(int)]
cv2.imwrite(os.path.splitext(A.sortie)[0]+'_controle.jpg',cv2.cvtColor(np.vstack([np.hstack(sh[:4]),np.hstack(sh[4:8])]),cv2.COLOR_RGB2BGR),[cv2.IMWRITE_JPEG_QUALITY,85])
