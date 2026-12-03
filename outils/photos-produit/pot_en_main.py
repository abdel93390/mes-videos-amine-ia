"""Pot tenu en main -> pot net d'une image GPT Image 2, collé sur le vrai plan qui bouge.
- calage GPT -> image de référence du plan : ECC affine sur le décor, puis similitude SIFT étiquette -> étiquette ;
- suivi image par image : homographie SIFT de l'étiquette (référence -> image n, de proche en proche si l'image est floue),
  coins lissés sur 5 images ;
- masque : silhouette du pot (enveloppe convexe), moins la « peau » (doigts, et aussi le pull bordeaux) de la vidéo ET de
  l'image GPT, trous bouchés : les doigts de la vidéo restent devant, image par image.
Usage : pot_en_main.py seg.mp4 debut fin ref gpt.png x0,y0,x1,y1 nom [ruban] [sans=N ...]   (debut/fin/ref : n° d'image dans seg.mp4)
Sortie : nom_frames.npy (images debut..fin-1 corrigées) + nom_ref.jpg (contrôle)."""
import cv2,numpy as np,sys
seg,a,b,ref,gpt,boite,nom=sys.argv[1],int(sys.argv[2]),int(sys.argv[3]),int(sys.argv[4]),sys.argv[5],[int(x) for x in sys.argv[6].split(',')],sys.argv[7]
RUBAN='ruban' in sys.argv[8:]
SANS=[int(x[5:]) for x in sys.argv[8:] if x.startswith('sans=')]   # images laissées telles quelles (ex. 1re image floue d'un geste rapide)
x0,y0,x1,y1=boite
cap=cv2.VideoCapture(seg);F=[];i=0
while i<b:
    ok,f=cap.read()
    if not ok:break
    if i>=a:F.append(f)
    i+=1
F=np.stack(F);R=ref-a;v=F[R].astype(np.float32);N=len(F);print('images',N)
g=cv2.resize(cv2.imread(gpt),(1080,1920),interpolation=cv2.INTER_AREA).astype(np.float32)
gr=lambda im:cv2.GaussianBlur(cv2.cvtColor(im.astype(np.float32),cv2.COLOR_BGR2GRAY),(0,0),2)
mk=np.full((1920,1080),255,np.uint8);mk[y0-60:y1+60,x0-60:x1+60]=0
W=np.eye(2,3,dtype=np.float32)
cc,W=cv2.findTransformECC(gr(v),gr(g),W,cv2.MOTION_AFFINE,(cv2.TERM_CRITERIA_EPS|cv2.TERM_CRITERIA_COUNT,300,1e-7),mk,5)
gw=cv2.warpAffine(g,W,(1080,1920),flags=cv2.INTER_LANCZOS4+cv2.WARP_INVERSE_MAP,borderMode=cv2.BORDER_REFLECT)
sift=cv2.SIFT_create(4000);BF=cv2.BFMatcher()
def kd(im,m):return sift.detectAndCompute(cv2.cvtColor(np.clip(im,0,255).astype(np.uint8),cv2.COLOR_BGR2GRAY),m)
def apparie(k1,d1,k2,d2):
    if d1 is None or d2 is None or len(d1)<2 or len(d2)<2:return [],None,None
    bon=[p for p,q in BF.knnMatch(d1,d2,k=2) if p.distance<0.75*q.distance]
    return bon,np.float32([k1[p.queryIdx].pt for p in bon]),np.float32([k2[p.trainIdx].pt for p in bon])
bm=np.zeros((1920,1080),np.uint8);bm[y0:y1,x0:x1]=255
bon,p1,p2=apparie(*kd(gw,bm),*kd(v,bm))
S_,_=cv2.estimateAffinePartial2D(p1,p2,method=cv2.RANSAC,ransacReprojThreshold=3.0)
gh=cv2.warpAffine(gw,S_,(1080,1920),flags=cv2.INTER_LANCZOS4,borderMode=cv2.BORDER_REFLECT)
print('ECC décor',round(cc,4),'similitude étiquette',np.round(S_,3).tolist())
def hsv(im,fl=0):
    im=np.clip(im,0,255).astype(np.uint8)
    if fl:im=cv2.GaussianBlur(im,(5,5),0)
    t=cv2.cvtColor(im,cv2.COLOR_BGR2HSV);return [t[...,k].astype(np.int16) for k in range(3)]
def peau(im):          # doigts et pull : rouge/orangé moyennement saturé (le rose de l'étiquette et le ruban sont plus saturés)
    h,s,vv=hsv(im,1);return ((s>=25)&(s<=125)&((h<=30)|(h>=165))&(vv>40)&~((s<45)&(vv>150))).astype(np.uint8)   # blanc tiède très clair = plastique
def rose(im):
    h,s,vv=hsv(im);return ((h>=140)&(h<=176)&(s>=110)&(vv>=110)).astype(np.uint8)
def nonpeau(im):       # tout sauf la peau ; les bords adoucis des lettres (rose -> blanc) comptent comme étiquette
    return (1-peau(im))|cv2.dilate(rose(im),np.ones((7,7),np.uint8))
def plus_grand(m):
    n,l,st,_=cv2.connectedComponentsWithStats(m.astype(np.uint8))
    return (l==1+np.argmax(st[1:,4])).astype(np.uint8) if n>1 else m.astype(np.uint8)
def boucher(m):
    m=m.astype(np.uint8);h_,w_=m.shape;ff=np.zeros((h_+2,w_+2),np.uint8);c=m.copy()*255
    cv2.floodFill(c,ff,(0,0),128);return ((c==255)|(c==0)).astype(np.uint8)
def composante(m,centre):
    n,l,st,_=cv2.connectedComponentsWithStats(m.astype(np.uint8));k=l[int(centre[1]),int(centre[0])]
    if k==0:k=1+np.argmax(st[1:,4]) if n>1 else 0
    return (l==k).astype(np.uint8)
lab=plus_grand(rose(v)*(bm>0))|plus_grand(rose(gh)*(bm>0));lab=plus_grand(lab)
rr=cv2.minAreaRect(cv2.findNonZero(lab));(cx,cy)=rr[0];P4=cv2.boxPoints(rr);e1,e2=P4[1]-P4[0],P4[2]-P4[1]
ev,eh=(e1,e2) if abs(e1[1])/np.linalg.norm(e1)>abs(e2[1])/np.linalg.norm(e2) else (e2,e1)
hh=np.linalg.norm(ev);ww=np.linalg.norm(eh);u=ev/hh;u=-u if u[1]<0 else u;p=np.array([-u[1],u[0]])
haut,bas=0.55,0.30;c=np.array([cx,cy]);top=c-u*hh*(0.5+haut);bot=c+u*hh*(0.5+bas)
band=np.zeros((1920,1080),np.uint8);L=0.62 if RUBAN else 0.56
cv2.fillPoly(band,[np.int32([top-p*ww*L,top+p*ww*L,bot+p*ww*L,bot-p*ww*L])],1)
def potpix(im):        # pixels du pot : étiquette rose (et bords des lettres), plastique blanc/gris clair, ruban rouge
    h,s_,vv=hsv(im,1);m=cv2.dilate(rose(im),np.ones((7,7),np.uint8))|((s_<45)&(vv>115))
    if RUBAN:m|=((h<=8)|(h>=174))&(s_>150)&(vv>60)
    return m.astype(np.uint8)
def pot(im):
    m=plus_grand(potpix(im)&band);m=cv2.morphologyEx(m,cv2.MORPH_CLOSE,cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(15,15)))
    return boucher(m)
pv,pg=pot(v),pot(gh);hull=cv2.dilate(pv|pg,np.ones((3,3),np.uint8))
ring=(cv2.dilate(hull,cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(51,51)))>0)&(hull==0)
gain=(v[ring].mean(0)/np.maximum(gh[ring].mean(0),1)).astype(np.float32)
lap=lambda im:cv2.Laplacian(cv2.cvtColor(np.clip(im,0,255).astype(np.uint8),cv2.COLOR_BGR2GRAY),cv2.CV_32F)[ring].var()
cible=lap(v);sig=min([0.0,0.3,0.5,0.7,0.9,1.1,1.3],key=lambda s_:abs(lap(cv2.GaussianBlur(gh,(0,0),s_) if s_ else gh)-cible))
print('gain',gain.round(3),'flou',sig,'netteté plan',round(float(cible)),'gpt',round(float(lap(gh))))
# couleurs : le blanc et le rose du nouveau pot calés sur ceux de l'ancien pot dans la vidéo (même lumière que la scène)
zp=cv2.erode(pv&pg,np.ones((7,7),np.uint8))>0
def niveaux(im):
    h,s_,vv=hsv(im,1);bl=zp&(s_<40)&(vv>120);ro=zp&(rose(im)>0)
    return im[bl].mean(0),im[ro].mean(0)
(wo,po),(wg,pg_)=niveaux(v),niveaux(gh);ka=np.clip((wo-po)/np.maximum(wg-pg_,1),0.7,1.4);ko=wo-ka*wg
print('blanc/rose ancien',wo.round(),po.round(),'gpt',wg.round(),pg_.round(),'pente',ka.round(3))
P=np.clip((cv2.GaussianBlur(gh,(0,0),sig) if sig else gh)*ka.astype(np.float32)+ko.astype(np.float32),0,255)
Pnp=nonpeau(gh)|(1-cv2.dilate(pg,np.ones((5,5),np.uint8)))   # hors du nouveau pot, le fond GPT peut recouvrir le bord de l'ancien pot
# suivi : référence -> n en direct ; si trop peu d'appariements, de proche en proche depuis l'image voisine déjà suivie
sm=cv2.dilate(hull,np.ones((15,15),np.uint8))*255;big=cv2.dilate(sm,np.ones((61,61),np.uint8))
KD=[kd(F[n].astype(np.float32),big) for n in range(N)];kr,dr=kd(v,sm)
def homog(p1,p2):
    if p1 is None or len(p1)<8:return None,0
    H,inl=cv2.findHomography(p1,p2,cv2.RANSAC,2.5)
    return (H,int(inl.sum())) if H is not None else (None,0)
Hs=[None]*N;NB=[0]*N;Hs[R]=np.eye(3)
for ordre in (range(R+1,N),range(R-1,-1,-1)):
    for n in ordre:
        bon,p1,p2=apparie(kr,dr,*KD[n]);H,k=homog(p1,p2)
        if k<40:
            m_=n-1 if n>R else n+1
            bon,q1,q2=apparie(*KD[m_],*KD[n]);T,k2=homog(q1,q2)
            if T is not None and k2>k:H,k=T@Hs[m_],-k2
        Hs[n]=H if H is not None else Hs[n-1 if n>R else n+1];NB[n]=k
print('appariements (négatif = de proche en proche)',NB)
xs,ys,ws,hs_=cv2.boundingRect(hull);C4=np.float32([[xs,ys],[xs+ws,ys],[xs+ws,ys+hs_],[xs,ys+hs_]]).reshape(-1,1,2)
coins=np.stack([cv2.perspectiveTransform(C4,Hs[n]).reshape(-1) for n in range(N)])
from scipy.signal import savgol_filter
bons=np.array([n for n in range(N) if NB[n]>=40 or n==R])
for n in range(N):                       # image mal suivie (floue, en mouvement rapide) : coins prolongés depuis les 4 bonnes voisines
    if n in bons:continue
    vo=bons[np.argsort(np.abs(bons-n))[:4]]
    coins[n]=[np.polyval(np.polyfit(vo,coins[vo,j],1),n) for j in range(coins.shape[1])]
print('images prolongées',[n for n in range(N) if n not in bons])
liss=savgol_filter(coins,7,2,axis=0,mode='interp') if N>=7 else coins   # lisse le tremblement sans retarder les gestes rapides
saut=np.abs(np.diff(coins,axis=0)).max(1);print('sauts des coins (px)',saut.round(0).astype(int).tolist())
out=[];ctr=np.float32([[[cx,cy]]])
for n in range(N):
    H=cv2.getPerspectiveTransform(C4.reshape(4,2),liss[n].reshape(4,2).astype(np.float32))
    f=F[n].astype(np.float32)
    pgn=cv2.warpPerspective(P,H,(1080,1920),flags=cv2.INTER_LANCZOS4,borderMode=cv2.BORDER_REFLECT)
    hn=cv2.warpPerspective(hull,H,(1080,1920),flags=cv2.INTER_NEAREST)
    gn=cv2.warpPerspective(Pnp,H,(1080,1920),flags=cv2.INTER_NEAREST)
    cn=cv2.perspectiveTransform(ctr,H)[0,0]
    m=boucher(plus_grand(nonpeau(f)&hn&gn))
    m=cv2.morphologyEx(m,cv2.MORPH_OPEN,np.ones((3,3),np.uint8))
    al=cv2.GaussianBlur(m.astype(np.float32),(0,0),1.0)[...,None]*(0 if n+a in SANS else 1)
    out.append(np.clip(f*(1-al)+pgn*al+0.5,0,255).astype(np.uint8))
    if n==R:
        vis=f.copy();vis[...,0]=np.maximum(vis[...,0],al[...,0]*255)
        cv2.imwrite(nom+'_ref.jpg',np.hstack([F[n][y0:y1,x0:x1],out[-1][y0:y1,x0:x1],vis[y0:y1,x0:x1].astype(np.uint8)]))
np.save(nom+'_frames.npy',np.stack(out));print('ok',nom)
