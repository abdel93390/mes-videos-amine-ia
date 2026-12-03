"""(Nommé par erreur etiquette_flacon.py les 28-29/11 : ce nom est celui de l'outil du petit flacon posé sur une table, MB1470, remis en place.)
Remplace l'étiquette du flacon concurrent par celle du produit de l'élève, image par image, en gardant le flacon dans la main.
v3 : l'étiquette est « fondue » dans le flacon (forme exacte de l'ancienne, lumière, couleur et flou de la scène, courbure du flacon).
Lancer avec l'environnement de l'IA (OpenCV) : ~/.cache/sr/env/bin/pip install opencv-python-headless scipy (une fois par session).
Usage : ~/.cache/sr/env/bin/python etiquette_en_main.py <base.mp4> <sortie.mp4> --images 14230-14309 --ref 14270 \
          --coins-ref 145,527,900,1555 --photo produit/img1.png --coins-photo 203,385,694,1027 \
          [--source src_origine.mp4 --ia [--meme-ia]] [--sans-y 1370-1470] [--chroma 0.8] [--controle dossier]
- base.mp4 : la vidéo où écrire (ex. base 1080) ; les images hors de --images sont recopiées telles quelles.
- --source : vidéo d'où prendre les images d'origine du plan (ex. 360x640 si la base a déjà une photo à cet endroit) ; --ia : les agrandir avec outils/ia-nettete.
- --coins-ref : rectangle de l'étiquette d'origine sur l'image --ref (coordonnées de la base) ; --coins-photo : rectangle de l'étiquette sur la photo du produit
  Les repérer sur une grille (une ligne tous les 50 px) : gauche/droite = bords du CORPS du flacon (pas le fond),
  haut = début du rose, bas = VRAI bas de l'étiquette (le trait sous le panneau blanc), pas le fond du flacon : sinon l'étiquette est étirée
  et recouvre l'arrondi du bas. Mêmes repères sur les deux, pour garder les proportions (voir JOURNAL.md).
- --sans-y : lignes à ignorer pour le suivi (sous-titres d'origine dans l'étiquette).
- --net : aucun flou ajouté (l'élève veut un produit net), étiquette arrêtée à son bord du bas, bas de la photo prolongé net.
- --zones : image des zones changées (fabriquer_etiquette.py, mode « effacer puis écrire » sur l'étiquette du concurrent, enroulée) :
  seules ces zones sont posées, tout le reste de l'étiquette d'origine est gardé tel quel. C'est le mode le plus intégré.
- --propre : la « photo » est une étiquette fabriquée par fabriquer_etiquette.py (déjà plate et sans lumière : rien à retirer). À préférer.
- --meme-ia : la nouvelle étiquette est posée sur l'image d'origine en petite définition puis repassée dans la même IA que la vidéo :
  même grain, même douceur, mêmes lettres « peintes » que le reste du flacon (le petit texte devient aussi flou que celui du concurrent).
- --chroma : part de la couleur de la scène reprise par le rose (0,8 par défaut : intégré ; 0 = rose exact de la photo, fait « collé »).
- --controle : écrit des images de contrôle (masque vert = étiquette d'origine, bleu = son bas blanc, rouge = doigts gardés).
- --coins-ref à 8 valeurs : pot penché ou vu de biais (haut gauche, haut droit, bas droit, bas gauche).
- --forme coins : la nouvelle étiquette remplit le quadrilatère (+ courbure) au lieu de la forme du rose détecté
  (lumière chaude : le rose n'était trouvé que sur la moitié de l'étiquette, MB1470 HD 02/12/2026).
- --courbure haut,bas : bords haut et bas arrondis vers le bas au milieu (part de la hauteur ; ex. 0.01,0.08) ; coins du bas
  pris au niveau des côtés, sinon des coins carrés dépassent du bas arrondi du pot.
- --devant masque.png : masque (blanc = devant) d'un objet sur le pot à garder devant l'étiquette (ex. ruban), dessiné sur l'image --ref.
- --net-flou S : avec --net, le flou est quand même gardé si l'original est flou de mouvement (flou mesuré >= S, ex. 1.1).
- --segment : n'écrit que les images du plan, sans perte (à recoller dans la vidéo finie).
- --coins-images coins.json : {image: [8 coins]} ; pour ces images, l'étiquette est posée sur ces coins au lieu d'être suivie
  (pot qui bouge vite, flou de mouvement : le suivi SIFT décroche). Coins mesurés sur le rose du pot puis lissés (MB1470 4:04, 03/12/2026).
Ensuite : teinte_etiquette.py (même rose que la scène) et avant_apres.py (image à montrer à l'élève avant le rendu).
Méthode (pour chaque image) :
 1. suivi : points SIFT de l'image --ref retrouvés dans l'image (homographie RANSAC), plus un champ de correction lissé
    calculé sur les écarts des points (le flacon est un cylindre : quand il tourne, une étiquette plate ne suit pas) ;
 2. forme : enveloppe du rose de l'étiquette d'origine + son bas blanc ; la nouvelle étiquette remplit exactement cette forme
    (ses bords sont ceux de l'ancienne : plus de coin qui dépasse ni de liseré) ; la photo est prolongée en rose uni au-delà de ses bords ;
 3. doigts : seuls les morceaux de peau venant de l'extérieur de l'étiquette restent devant ;
 4. lumière et couleur : l'éclairage de la photo est retiré, celui de la scène est appliqué (rose et blanc de l'étiquette d'origine) ;
    chaque pixel est traité comme un mélange blanc/rose, donc le texte blanc reste blanc ;
 5. flou : même netteté que l'étiquette d'origine (comparée sur son texte) ; réglages lissés dans le temps (pas de scintillement)."""
import sys,os,argparse,subprocess,json,numpy as np,cv2
from PIL import Image
p=argparse.ArgumentParser();p.add_argument('base');p.add_argument('sortie');p.add_argument('--images',required=True);p.add_argument('--ref',type=int,required=True)
p.add_argument('--coins-ref',required=True);p.add_argument('--photo',required=True);p.add_argument('--coins-photo',required=True);p.add_argument('--source');p.add_argument('--ia',action='store_true')
p.add_argument('--sans-y',default='');p.add_argument('--chroma',type=float,default=0.8);p.add_argument('--controle',default='');p.add_argument('--meme-ia',action='store_true');p.add_argument('--propre',action='store_true');p.add_argument('--zones',default='');p.add_argument('--net',action='store_true')
p.add_argument('--devant',default='');p.add_argument('--forme',default='rose',choices=['rose','coins']);p.add_argument('--segment',action='store_true');p.add_argument('--courbure',default='');p.add_argument('--net-flou',type=float,default=0)
p.add_argument('--coins-images',default='',help='JSON {image: 8 coins} : coins donnés image par image (pot trop rapide ou trop flou pour le suivi)')
A=p.parse_args();a0,b0=map(int,A.images.split('-'))
def probe(v):
    s=json.loads(subprocess.run(['ffprobe','-v','error','-select_streams','v','-show_entries','stream=width,height,r_frame_rate','-of','json',v],capture_output=True,text=True).stdout)['streams'][0]
    n,d=map(int,s['r_frame_rate'].split('/'));return s['width'],s['height'],n/d
W,H,fps=probe(A.base);K=W/1080  # réglages donnés pour une largeur de 1080
def lire(v,a,b,w,h):
    raw=subprocess.run(['ffmpeg','-v','error','-i',v,'-vf',f"select='between(n\\,{a}\\,{b})'",'-vsync','0','-f','rawvideo','-pix_fmt','rgb24','-'],capture_output=True).stdout
    return np.frombuffer(raw,np.uint8).reshape(-1,h,w,3)
src=A.source or A.base;sw,sh_,_=probe(src);F=lire(src,a0,b0,sw,sh_);F0=F
if A.meme_ia and not ((sw,sh_)!=(W,H) and A.ia):sys.exit('--meme-ia demande --source <vidéo petite définition> et --ia')
if (sw,sh_)!=(W,H):
    if A.ia:
        sys.path.insert(0,os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','ia-nettete'));from sr import charge,agrandit
        m=charge('general');F=np.stack([agrandit(m,f,(W,H)) for f in F])
    else:F=np.stack([np.asarray(Image.fromarray(f).resize((W,H),Image.LANCZOS)) for f in F])
N=len(F);_c=list(map(float,A.coins_ref.split(',')))
if len(_c)==8:Qref=np.float32(_c).reshape(4,2)  # pot penché : 4 coins (haut gauche, haut droit, bas droit, bas gauche)
else:x0,y0,x1,y1=_c;Qref=np.float32([[x0,y0],[x1,y0],[x1,y1],[x0,y1]])
px0,py0,px1,py1=map(int,A.coins_photo.split(','))
g=lambda a:cv2.cvtColor(np.ascontiguousarray(a),cv2.COLOR_RGB2GRAY)
od=lambda n:np.ones((max(1,round(n*K)),)*2,np.uint8)
def rose_de(f):  # rose de l'étiquette : peu de vert, plus de bleu que de vert (la peau, même dans l'ombre, a l'inverse)
    r,gg,b=f[...,0],f[...,1],f[...,2];return ((r>80)&(gg<0.33*r)&(b>1.05*gg)&(r-b>10))|((r>55)&(gg<0.2*r))  # + bord rouge foncé dans l'ombre
def blanc_de(f):
    mx=f.max(2);return (f.min(2)>150)&((mx-f.min(2))<0.22*mx)
def nconv(v,m,s):
    m=m.astype(np.float32);num=cv2.GaussianBlur(v*m,(0,0),s);den=cv2.GaussianBlur(m,(0,0),s);return num/np.maximum(den,1e-4),den
def remplir_trous(m):
    x=cv2.copyMakeBorder(m.astype(np.uint8)*255,1,1,1,1,cv2.BORDER_CONSTANT,0);cv2.floodFill(x,None,(0,0),128);return x[1:-1,1:-1]!=128
def enveloppe(m):
    o=np.zeros(m.shape,np.uint8);cs,_=cv2.findContours(m.astype(np.uint8),cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_SIMPLE)
    cv2.fillPoly(o,[cv2.convexHull(np.concatenate(cs))],1);return o>0
def persp(Hm,x,y):
    d=Hm[2,0]*x+Hm[2,1]*y+Hm[2,2];return (Hm[0,0]*x+Hm[0,1]*y+Hm[0,2])/d,(Hm[1,0]*x+Hm[1,1]*y+Hm[1,2])/d

# 1. texture : étiquette de la photo, éclairage de la photo retiré (sauf sur le blanc), prolongée en rose uni au-delà de ses bords
P=np.asarray(Image.open(A.photo).convert('RGB')).astype(np.float32);T=P[py0:py1,px0:px1].copy()
pk=cv2.erode(rose_de(T).astype(np.uint8),np.ones((5,5),np.uint8))>0
St,_=nconv(T.mean(2),pk,35);St=np.clip(St/np.median(T.mean(2)[pk]),0.6,1.5)
satP=np.clip((T.max(2)-T.min(2))/np.maximum(T.max(2),1)/0.5,0,1);T=T if (A.propre or A.zones) else np.clip(T/(1+(St-1)*satP)[...,None],0,255)
M=160;Tp=np.zeros((T.shape[0]+2*M,T.shape[1]+2*M,3),np.float32);Tp[M:-M,M:-M]=T
lisse1=lambda v,s:cv2.GaussianBlur(v[:,None,:].astype(np.float32),(0,0),sigmaX=0.1,sigmaY=s)[:,0,:]
cg,cd=lisse1(np.median(T[:,14:34],1),25),lisse1(np.median(T[:,-30:-12],1),25);ch,cb=lisse1(np.median(T[6:26],0),25),lisse1(np.median(T[-26:-6],0),25)
Tp[M:-M,:M]=cg[:,None];Tp[M:-M,-M:]=cd[:,None];Tp[:M,M:-M]=ch[None];Tp[-M:,M:-M]=cb[None]  # bords : couleur du bord, sans rayures
Tp[:M,:M]=(cg[0]+ch[0])/2;Tp[:M,-M:]=(cd[0]+ch[-1])/2;Tp[-M:,:M]=(cg[-1]+cb[0])/2;Tp[-M:,-M:]=(cd[-1]+cb[-1])/2
Tp[M:-M,M:M+12]=cg[:,None];Tp[M:-M,-M-10:-M]=cd[:,None]  # halo du bord de la photo
marge=np.ones(Tp.shape[:2],bool);marge[M:-M,M+12:-M-10]=False
if A.net:marge[-M:]=False  # bas : prolongé net (pas de bande floue sous l'étiquette)
Tp[marge]=cv2.GaussianBlur(Tp,(0,0),6)[marge]
MaskT=None
if A.courbure:  # pot vu d'en haut : les bords haut et bas de l'étiquette s'arrondissent vers le bas au milieu (haut, bas = part de la hauteur)
    ch,cb=map(float,A.courbure.split(','));Th,Tw=T.shape[:2];Yt,Xt=np.mgrid[0:Tp.shape[0],0:Tp.shape[1]].astype(np.float32)
    u=np.clip((Xt-M-Tw/2)/(Tw/2),-1,1);v=np.clip((Yt-M)/Th,0,1);dy=Th*(ch+(cb-ch)*v)*(1-u*u)
    Tp=cv2.remap(Tp,Xt,Yt-dy,cv2.INTER_CUBIC,borderMode=cv2.BORDER_REPLICATE)
    MaskT=((Xt>=M)&(Xt<=M+Tw)&(Yt>=M+Th*ch*(1-u*u)-3)&(Yt<=M+Th+Th*cb*(1-u*u))).astype(np.float32)
Qtex=np.float32([[M,M],[M+T.shape[1],M],[M+T.shape[1],M+T.shape[0]],[M,M+T.shape[0]]])
Hpi=np.linalg.inv(cv2.getPerspectiveTransform(Qtex,Qref))
satT=((Tp.max(2)-Tp.min(2))/np.maximum(Tp.max(2),1)).astype(np.float32)
Zp=None
if A.zones:  # zones changées, au format de la texture (marges = rien de changé)
    Zp=cv2.copyMakeBorder(np.asarray(Image.open(A.zones).convert('L')).astype(np.float32)/255,M,M,M,M,cv2.BORDER_REPLICATE)  # zone au bord de l'étiquette : prolongée (bas des icônes)
    if Zp.shape[:2]!=Tp.shape[:2]:sys.exit('--zones : même taille que la photo attendue')
roseT=cv2.erode(rose_de(Tp).astype(np.uint8),np.ones((5,5),np.uint8))>0;blancT=blanc_de(Tp)
interieur=np.zeros(Tp.shape[:2],bool);interieur[M:-M,M:-M]=True  # couleurs mesurées sur la vraie étiquette, pas sur ses marges
mu_rose_t=Tp[roseT&interieur].mean(0);mu_blanc_t=Tp[blancT&interieur&(np.arange(Tp.shape[0])[:,None]>M+T.shape[0]*0.7)].mean(0)

# 2. suivi (une fois par image, gardé pour les deux passes)
sift=cv2.SIFT_create(4000);mref=np.zeros((H,W),np.uint8);cv2.fillConvexPoly(mref,Qref.astype(np.int32),255)
if A.sans_y:ya,yb=map(int,A.sans_y.split('-'));mref[ya:yb]=0
kr,dr=sift.detectAndCompute(g(F[A.ref-a0]),mref);bf=cv2.BFMatcher();G=8
def suivi(fr):
    kt,dt=sift.detectAndCompute(g(fr),None)
    if dt is None:return None
    good=[m for m,n in bf.knnMatch(dr,dt,k=2) if m.distance<0.7*n.distance]
    if len(good)<12:return None
    ps=np.float32([kr[m.queryIdx].pt for m in good]);cs=np.float32([kt[m.trainIdx].pt for m in good])
    Hm,inl=cv2.findHomography(ps,cs,cv2.RANSAC,4.0*K)
    if Hm is None or inl.sum()<10:return None
    hx,hy=persp(Hm,ps[:,0],ps[:,1]);d=np.stack([cs[:,0]-hx,cs[:,1]-hy],1);ok=np.hypot(d[:,0],d[:,1])<30*K
    ps2,d2=ps[ok],d[ok];keep=np.zeros(len(ps2),bool)
    for i in range(len(ps2)):  # écart cohérent avec les 8 voisins, sinon point faux
        nb=np.argsort(np.hypot(*(ps2-ps2[i]).T))[1:9]
        if len(nb)>=4 and np.hypot(*(d2[i]-np.median(d2[nb],0)))<5*K:keep[i]=True
    ps2,d2=ps2[keep],d2[keep];gh,gw=H//G+1,W//G+1;Wg=np.zeros((gh,gw),np.float32);Dx=Wg.copy();Dy=Wg.copy()
    ix=np.clip((ps2[:,0]/G).round().astype(int),0,gw-1);iy=np.clip((ps2[:,1]/G).round().astype(int),0,gh-1)
    np.add.at(Wg,(iy,ix),1);np.add.at(Dx,(iy,ix),d2[:,0]);np.add.at(Dy,(iy,ix),d2[:,1])
    s=70*K/G;Wb=cv2.GaussianBlur(Wg,(0,0),s);k0=1.5/(2*np.pi*s*s)
    return Hm,(cv2.GaussianBlur(Dx,(0,0),s)/(Wb+k0)).astype(np.float32),(cv2.GaussianBlur(Dy,(0,0),s)/(Wb+k0)).astype(np.float32),int(inl.sum())

def lisser_suivi(SV,W=3):  # animation 3D = mouvement fluide : coins de l'étiquette lissés (polynôme d'ordre 2 sur 7 images, pondéré par les points suivis)
    idx=[t for t,s in enumerate(SV) if s is not None];out=list(SV)
    if len(idx)<4:return out
    Q=np.array([cv2.perspectiveTransform(Qref[None],SV[t][0])[0] for t in idx]);w=np.array([SV[t][3] for t in idx],float)
    for i,t in enumerate(idx):
        sel=[j for j in range(len(idx)) if abs(idx[j]-t)<=W];x=np.array([idx[j]-t for j in sel],float);ww=np.sqrt(w[sel])
        deg=2 if len(sel)>=5 else 1;Qs=np.zeros((4,2),np.float32)
        for c in range(4):
            for k in range(2):Qs[c,k]=np.polyval(np.polyfit(x,Q[sel,c,k],deg,w=ww),0)
        nb=[j for j in sel if abs(idx[j]-t)<=2];wn=w[nb]/w[nb].sum()
        Dx=sum(SV[idx[j]][1]*a for j,a in zip(nb,wn)).astype(np.float32);Dy=sum(SV[idx[j]][2]*a for j,a in zip(nb,wn)).astype(np.float32)
        out[t]=(cv2.getPerspectiveTransform(Qref,Qs),Dx,Dy,SV[t][3])
    return out
yy,xx=np.mgrid[0:H,0:W].astype(np.float32)
DEV=(np.asarray(Image.open(A.devant).convert('L')).astype(np.float32)/255) if A.devant else None

def rendu(t,fr,sv,par=None):
    f=fr.astype(np.float32);Hm,Dx,Dy=sv[:3];Hi=np.linalg.inv(Hm);qx,qy=persp(Hi,xx,yy)
    for _ in range(3):
        mx_,my_=(qx/G).astype(np.float32),(qy/G).astype(np.float32)
        qx,qy=persp(Hi,xx-cv2.remap(Dx,mx_,my_,cv2.INTER_LINEAR,borderValue=0),yy-cv2.remap(Dy,mx_,my_,cv2.INTER_LINEAR,borderValue=0))
    ux,uy=[v.astype(np.float32) for v in persp(Hpi,qx,qy)]
    Q=cv2.perspectiveTransform(Qref[None],Hm)[0];ech=np.sqrt(cv2.contourArea(Q)/cv2.contourArea(Qtex))
    Tu=cv2.GaussianBlur(Tp,(0,0),max(0.45/ech-0.3,0.01)) if ech<1 else Tp  # anti-crénelage quand l'étiquette rapetisse
    lab=cv2.remap(Tu,ux,uy,cv2.INTER_CUBIC,borderMode=cv2.BORDER_REFLECT);sat=cv2.remap(satT,ux,uy,cv2.INTER_LINEAR,borderMode=cv2.BORDER_REFLECT)
    msk=np.zeros((H,W),np.uint8);cv2.fillConvexPoly(msk,Q.astype(np.int32),1);zone=cv2.dilate(msk,od(61))>0
    r,gg,b=f[...,0],f[...,1],f[...,2]
    peau=((r>110)&(gg>0.38*r)&(b<0.95*gg)&(r-gg>25)).astype(np.uint8);peau=cv2.morphologyEx(peau,cv2.MORPH_OPEN,od(7))
    # forme exacte de l'étiquette d'origine : enveloppe de son rose, puis son bas blanc, puis enveloppe du tout
    rose=cv2.morphologyEx((rose_de(f)&zone).astype(np.uint8),cv2.MORPH_CLOSE,od(15));n_,lb_,st_,_=cv2.connectedComponentsWithStats(rose)
    R0=np.zeros((H,W),bool)
    for k in range(1,n_):
        if st_[k,cv2.CC_STAT_AREA]>400*K*K:
            c=lb_==k
            if (c&(msk>0)).sum()>0.5*c.sum():R0|=c
    if not R0.any() and A.forme!='coins':return fr,None
    pres=cv2.dilate(R0.astype(np.uint8),od(31))>0  # liseré : petits morceaux roses collés à l'étiquette
    for k in range(1,n_):
        if 40*K*K<st_[k,cv2.CC_STAT_AREA]<=400*K*K and pres[lb_==k].mean()>0.5:R0|=lb_==k
    if DEV is not None:R0&=cv2.dilate(msk,od(21))>0  # objet rouge posé sur le flacon (ruban) : la forme reste celle de l'étiquette
    if A.forme=='coins':R0=(cv2.remap(MaskT,ux,uy,cv2.INTER_LINEAR,borderValue=0)>0.5) if MaskT is not None else msk>0  # étiquette d'origine mal vue à sa couleur (lumière chaude, ombre) : forme = coins suivis
    R=enveloppe(R0);ys_=np.where(R.any(1))[0];ytop,ybot=ys_.min(),ys_.max()
    bl=blanc_de(f);qb=int(min(H-1,Q[:,1].max()+8*K));ext=np.zeros_like(R)
    xs_=np.where(R[ybot-max(3,(ybot-ytop)//12):ybot+1].any(0))[0];xl,xr=xs_.min(),xs_.max()
    for y in range(ybot+1,qb):
        seg=bl[y,xl:xr+1]
        if seg.mean()<0.5:break
        ext[y,xl:xr+1]=seg
    R=enveloppe(remplir_trous(cv2.morphologyEx((R|ext).astype(np.uint8),cv2.MORPH_CLOSE,od(9))>0))
    # bord clair de l'étiquette d'origine entre le rose et les doigts (18 px au plus)
    pe=peau>0;clair=(f.min(2)>130)|rose_de(f);lim=round(30*K)
    for y in range(ytop,min(H,qb)):
        row=np.where(R[y])[0]
        if len(row)==0:continue
        a_,b_=row.min(),row.max();s_=np.where(pe[y,max(0,a_-lim):a_])[0]
        if len(s_):
            x_=max(0,a_-lim)+s_.max()
            if clair[y,x_:a_].mean()>0.6:R[y,x_:a_]=True
        s_=np.where(pe[y,b_+1:b_+1+lim])[0]
        if len(s_) and s_.min()>0 and clair[y,b_+1:b_+1+s_.min()].mean()>0.6:R[y,b_+1:b_+1+s_.min()]=True
    # doigts devant l'étiquette : seulement les morceaux de peau qui viennent de l'extérieur
    dehors=~cv2.dilate(R.astype(np.uint8),od(9)).astype(bool);nn,lb,_,_=cv2.connectedComponentsWithStats(peau)
    garde=np.zeros(nn,bool);garde[np.unique(lb[dehors&pe])]=True;garde[0]=False;doigts=garde[lb];Rin=R&~doigts
    # lumière de la scène (rose et blanc de l'étiquette d'origine, sans son texte)
    ero=cv2.erode(Rin.astype(np.uint8),od(7))>0
    ro=ero&(cv2.erode(rose_de(f).astype(np.uint8),od(5))>0);ke=max(3,round(10*ech/K));bo=ero&(cv2.erode(blanc_de(f).astype(np.uint8),np.ones((ke,ke),np.uint8))>0)  # blanc épais (panneau), pas le texte
    L=f.mean(2);mr=np.median(L[ro]) if ro.sum()>200 else 1;mb=np.median(L[bo]) if bo.sum()>200 else 1
    rel=np.where(ro,L/mr,np.where(bo,L/mb,0));sf=float(np.clip(15*ech,8*K,30*K))
    def ombre(m,sg):
        S1,d1=nconv(rel,m,sg);S2,d2=nconv(rel,m,4*sg);w1=np.clip(d1/0.1,0,1);return w1*S1+(1-w1)*np.where(d2>0.01,S2,1),d1
    S0,_=ombre(ro|bo,sf);ok=(np.abs(np.log(np.maximum(rel,1e-3)/np.maximum(S0,1e-3)))<0.2)  # motifs et icônes de l'ancienne étiquette : pas de la lumière
    Sr,dr_=ombre(ro&ok,sf);Sb,db_=ombre(bo&ok,3*sf)  # le blanc (panneau) est éclairé de façon douce : plus large, pas de taches
    wr_=dr_/np.maximum(dr_+cv2.GaussianBlur((bo&ok).astype(np.float32),(0,0),sf),1e-4)
    S=np.clip(wr_*Sr+(1-wr_)*Sb,0.45,1.5)
    if par is None:
        g_rose=(f[ro]/S[ro][:,None]).mean(0)/mu_rose_t if ro.sum()>200 else np.ones(3)
        g_blanc=(f[bo]/S[bo][:,None]).mean(0)/mu_blanc_t if bo.sum()>200 else np.ones(3)
    else:g_rose,g_blanc=par['g_rose'],par['g_blanc']
    Po=g_rose*mu_rose_t;Wo=g_blanc*mu_blanc_t;Pc=(1-A.chroma)*mu_rose_t*(Po.mean()/mu_rose_t.mean())+A.chroma*Po
    # chaque pixel = mélange blanc/rose (+ écart de lumière gris) : on change le blanc et le rose, on garde le mélange
    d=mu_rose_t-mu_blanc_t;al=((lab-mu_blanc_t)@d)/(d@d);e=lab-(mu_blanc_t+al[...,None]*d)
    # panneau blanc de NOTRE étiquette : lumière douce du blanc seulement (sinon taches venues des icônes de l'ancienne)
    kp=max(3,int(9*ech/0.5));pan=cv2.morphologyEx((al<0.25).astype(np.uint8),cv2.MORPH_OPEN,np.ones((kp,kp),np.uint8)).astype(np.float32)
    pan=cv2.GaussianBlur(pan,(0,0),3);S=pan*np.clip(Sb,0.45,1.5)+(1-pan)*S
    new=(Wo+al[...,None]*(Pc-Wo)+e.mean(2,keepdims=True)*(Wo.mean()/mu_blanc_t.mean()))*S[...,None]
    if Zp is not None:  # étiquette du concurrent modifiée : même étiquette, donc on garde SA lumière, couleur par couleur, prise sur son rose autour
        sg=float(np.clip(20*ech,10*K,40*K));kb=max(3,round(10*ech/K))
        ro_t=(cv2.erode(rose_de(lab).astype(np.uint8),np.ones((5,5),np.uint8))>0)&ero
        bo_t=(cv2.erode(blanc_de(lab).astype(np.uint8),np.ones((kb,kb),np.uint8))>0)&ero
        def rapport_(mf,mt,s_):  # lumière de la vidéo / lumière de l'image de référence, couleur par couleur, sur une même matière
            r_=np.ones_like(lab)
            for c in range(3):
                cf,df=nconv(f[...,c],mf,s_);ct,dt_=nconv(lab[...,c],mt,s_);cf2,_=nconv(f[...,c],mf,4*s_);ct2,_=nconv(lab[...,c],mt,4*s_)
                r_[...,c]=np.where((df>0.02)&(dt_>0.02),cf/np.maximum(ct,1),cf2/np.maximum(ct2,1))
            return np.clip(r_,0.4,2.5)
        rr=rapport_(ro,ro_t,sg);rb=rapport_(bo&ok,bo_t,2*sg)  # le rose pour le rose, le blanc pour le blanc (lettres blanches comprises)
        a_=np.clip(al,0,1)[...,None];new=lab*(a_*rr+(1-a_)*rb)
    # même flou que l'original (netteté comparée sur le texte de l'étiquette)
    zt=ero&~(cv2.dilate(doigts.astype(np.uint8),od(15))>0)
    def regle(im,s):  # s > 0 : flou ; s < 0 : plus net (masque de netteté)
        return cv2.GaussianBlur(im,(0,0),s*K) if s>0 else (im+(-s)*(im-cv2.GaussianBlur(im,(0,0),1.2*K)) if s<0 else im)
    def nettete(im):
        l=im.mean(2).astype(np.float32);gm=np.hypot(cv2.Sobel(l,cv2.CV_32F,1,0),cv2.Sobel(l,cv2.CV_32F,0,1))[zt];v=l[zt]
        return np.percentile(gm,99)/max(np.percentile(v,97)-np.percentile(v,3),1)
    if par is None:
        no=nettete(f);sig=min((abs(nettete(regle(new,s))-no),s) for s in (-1.2,-0.8,-0.4,0,0.5,0.8,1.1,1.5,2,2.6,3.4,4.5))[1]
        if A.net and not (A.net_flou and sig>=A.net_flou):sig=min(sig,0)  # --net-flou : flou gardé quand le pot est flou de mouvement
    else:sig=par['sigma']
    new=regle(new,sig)
    if A.net:  # l'étiquette va jusqu'à son bord du bas, pas plus loin (le bas du flacon reste l'original, net)
        bas=np.zeros((H,W),np.uint8);cv2.fillConvexPoly(bas,Q.astype(np.int32),1)
        if MaskT is not None:bas=(cv2.remap(MaskT,ux,uy,cv2.INTER_LINEAR,borderValue=0)>0.5).astype(np.uint8)  # bas arrondi, pas de coins
        kd=max(2,round(10*ech/0.5))
        noy=np.zeros((2*kd+1,1),np.uint8);noy[:kd+1]=1;bas_=cv2.dilate(bas,noy)>0  # + kd px vers le bas (bord arrondi) ; ancre au centre !
        zb=np.zeros_like(bas_);zb[int(ytop+0.6*(ybot-ytop)):,xl:xr+1]=True  # bas de l'étiquette seulement, sur sa largeur
        colbas=np.where(bas_.any(0),H-1-np.argmax(bas_[::-1],0),H)
        Rin=(Rin|(bas_&zb&~doigts))&(np.arange(H)[:,None]<=colbas[None,:])
    if Zp is not None:Rin=Rin&(cv2.remap(Zp,ux,uy,cv2.INTER_LINEAR,borderValue=0)>0.5)
    a=cv2.GaussianBlur(Rin.astype(np.float32),(0,0),1.2*K)
    if DEV is not None:a=a*(1-np.clip(cv2.warpPerspective(DEV,Hm,(W,H),flags=cv2.INTER_LINEAR),0,1))  # ruban gardé devant
    a=a[...,None];out=np.clip(f*(1-a)+np.clip(new,0,255)*a,0,255).astype(np.uint8)
    if A.controle and par is not None and t%10==0:
        c=f.copy();c[R0]=c[R0]*0.5+np.array([0,255,0])*0.5;c[ext]=c[ext]*0.5+np.array([0,0,255])*0.5;c[doigts]=c[doigts]*0.5+np.array([255,0,0])*0.5
        Image.fromarray(np.concatenate([c.astype(np.uint8),out],1)).save(os.path.join(A.controle,f'controle_{a0+t}.jpg'),quality=85)
    return out,dict(g_rose=g_rose,g_blanc=g_blanc,sigma=sig)

if A.controle:os.makedirs(A.controle,exist_ok=True)
CI={int(k):np.float32(v).reshape(4,2) for k,v in json.load(open(A.coins_images)).items()} if A.coins_images else {}
def suivi_ou_coins(t,fr):  # --coins-images : la position de l'étiquette est donnée, pas suivie
    if a0+t in CI:z=np.zeros((H//G+1,W//G+1),np.float32);return cv2.getPerspectiveTransform(Qref,CI[a0+t]),z,z.copy(),100
    return suivi(fr)
SV=[suivi_ou_coins(t,fr) for t,fr in enumerate(F)];faibles=[a0+t for t,s in enumerate(SV) if s is None]
SV=lisser_suivi(SV)
infos=[rendu(t,F[t],SV[t])[1] if SV[t] is not None else None for t in range(N)]
def lisse(k,t,w=5):
    v=[i[k] for i in infos[max(0,t-w//2):t+w//2+1] if i is not None];return np.median(np.array(v,np.float64),0)
OUT=[]
for t in range(N):
    if infos[t] is None:OUT.append(F[t]);continue
    OUT.append(rendu(t,F[t],SV[t],dict(g_rose=lisse('g_rose',t),g_blanc=lisse('g_blanc',t),sigma=float(lisse('sigma',t))))[0])
if A.meme_ia:  # même chemin que la vidéo : étiquette posée sur l'image d'origine en petite définition, puis la même IA agrandit le tout
    for t in range(N):
        u=F[t].astype(np.float32);e=OUT[t].astype(np.float32)
        a=cv2.morphologyEx((np.abs(e-u).max(2)>3).astype(np.uint8),cv2.MORPH_CLOSE,np.ones((9,9),np.uint8))
        a=cv2.GaussianBlur(cv2.dilate(a,np.ones((7,7),np.uint8)).astype(np.float32),(0,0),2)
        a3=cv2.resize(a,(sw,sh_),interpolation=cv2.INTER_AREA)[...,None];e3=cv2.resize(e,(sw,sh_),interpolation=cv2.INTER_AREA)
        r=agrandit(m,np.clip(F0[t].astype(np.float32)*(1-a3)+e3*a3,0,255).round().astype(np.uint8),(W,H)).astype(np.float32)
        Aa=cv2.GaussianBlur(cv2.dilate((a>0.01).astype(np.uint8),np.ones((25,25),np.uint8)).astype(np.float32),(0,0),6)[...,None]
        OUT[t]=np.clip(u*(1-Aa)+r*Aa,0,255).astype(np.uint8)
if A.segment:  # seulement les images du plan, sans perte (à recoller ensuite dans la vidéo)
    wr=subprocess.Popen(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}','-r',str(fps),'-i','-','-c:v','libx264','-qp','0','-preset','ultrafast','-pix_fmt','yuv444p',A.sortie],stdin=subprocess.PIPE)
    for o in OUT:wr.stdin.write(np.ascontiguousarray(o).tobytes())
    wr.stdin.close();wr.wait();print(f"écrit : {A.sortie} ; segment {a0}-{b0} seul"+(f" ; suivi trop faible : {faibles}" if faibles else ""));sys.exit()
wr=subprocess.Popen(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}','-r',str(fps),'-i','-','-i',A.base,'-map','0:v','-map','1:a?','-c:v','libx264','-crf','12','-preset','veryfast','-pix_fmt','yuv420p','-c:a','copy',A.sortie],stdin=subprocess.PIPE)
rd=subprocess.Popen(['ffmpeg','-v','error','-i',A.base,'-f','rawvideo','-pix_fmt','rgb24','-'],stdout=subprocess.PIPE);n=0;fs=W*H*3
while len(raw:=rd.stdout.read(fs))==fs:
    wr.stdin.write(OUT[n-a0].tobytes() if a0<=n<=b0 else raw);n+=1
wr.stdin.close();wr.wait();print(f"écrit : {A.sortie} ; images {a0}-{b0} traitées"+(f" ; suivi trop faible (gardées telles quelles) : {faibles}" if faibles else ""))
