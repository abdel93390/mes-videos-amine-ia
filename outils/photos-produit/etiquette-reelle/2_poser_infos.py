# Étape 2 : pose les informations Betalia (photo produit, même mise en page) sur l'étiquette vierge du vrai flacon (image 10100).
# Géométrie réelle : pour chaque colonne, haut du rose, haut et bas du bandeau blanc mesurés sur le flacon ; horizontal en arcsin (cylindre).
import os,json,numpy as np,cv2
from scipy import ndimage
from PIL import Image
E='/home/user/amine-monteur-video-ia/travail/MYBEET/hd/etiq';D='/home/user/amine-monteur-video-ia/travail/MYBEET'
propre=np.load(os.path.join(E,'propre.npy')).astype(np.float32);rose,pan,masque=np.load(os.path.join(E,'zones.npy'));g=json.load(open(os.path.join(E,'geo.json')))
X0,X1,Y0=g['X0'],g['X1'],g['Y0'];H,W=propre.shape[:2];PHI=np.radians(65)
# photo produit : étiquette rose et bandeau blanc
ph=np.array(Image.open(os.path.join(D,'produit','betalia_photo1_corrigee.png')).convert('RGB')).astype(np.float32);pa=ph.astype(int)
prk=(pa[...,0]>150)&(pa[...,1]<90)&(pa[...,0]-pa[...,1]>80);prk[:330]=False;prk[1080:]=False   # rose de l'étiquette (pas le fond rose de la photo : bornes)
lab,n=ndimage.label(prk);j=int(np.argmax(ndimage.sum(prk,lab,range(1,n+1))))+1;rp=ndimage.binary_fill_holes(ndimage.binary_closing(lab==j,iterations=8))
ys,xs=np.nonzero(rp);px0,px1,py0=xs.min(),xs.max(),ys.min()
cols=np.arange(px0+20,px1-20);bas=np.array([np.nonzero(rp[:,c])[0].max() for c in cols])
ppy0=int(np.median(bas))   # haut du bandeau blanc (bas du rose au milieu)
cot=[np.nonzero(rp[:,c])[0].max() for c in range(px0+4,px0+16)]+[np.nonzero(rp[:,c])[0].max() for c in range(px1-16,px1-4)]
ppy1=int(np.median(cot))-3   # bas du bandeau = bas de l'étiquette (bords roses), avant le fond du flacon et la gélule posée devant
wb=(pa.min(2)>200);wcol=np.nonzero(wb[(ppy0+ppy1)//2,px0-10:px1+10])[0];ppx0,ppx1=px0-10+wcol.min()+6,px0-10+wcol.max()-6
py0=py0+10   # sous le liseré blanc du haut de l'étiquette sur la photo
print('photo : étiquette x',px0,px1,'haut',py0,'bandeau y',ppy0,ppy1,'x',ppx0,ppx1)
# géométrie mesurée sur le flacon, colonne par colonne (lissée)
xc=np.arange(X0,X1+1);xn=(xc-(X0+X1)/2)/((X1-X0)/2)
def courbe(m,haut=True):
    v=np.array([(np.nonzero(m[:,c])[0].min() if haut else np.nonzero(m[:,c])[0].max()) if m[:,c].any() else np.nan for c in xc],float)
    ok=~np.isnan(v)&(np.abs(xn)<0.92);A=np.stack([np.ones_like(xn),np.sqrt(np.clip(1-xn**2,0,1))],1);c_,b_=np.linalg.lstsq(A[ok],v[ok],rcond=None)[0]
    return c_+b_*np.sqrt(np.clip(1-xn**2,0,1)),b_
Yt,bt=courbe(rose,True);Ypt,bp=courbe(pan,True);Ypb,bb=courbe(pan,False)
print('ellipses mesurées (px) : haut',round(bt,1),'bandeau haut',round(bp,1),'bandeau bas',round(bb,1))
u=np.arcsin(np.clip(xn*np.sin(PHI),-1,1))/PHI   # position à plat sur l'étiquette, -1..1
P=g['pan'];upan0,upan1=np.interp(P[0],xc,u),np.interp(P[1],xc,u);dp=(upan1-upan0)*0.07;upan0+=dp;upan1-=dp   # éléments du bandeau un peu rentrés
mx=np.zeros((H,W),np.float32)-1;my=np.zeros((H,W),np.float32)-1;zone=np.zeros((H,W),np.uint8)
for i,c in enumerate(xc):
    r0,r1,r2=int(np.floor(Yt[i])),int(np.round(Ypt[i])),int(np.ceil(Ypb[i]))
    if abs(u[i])>0.965:continue   # bords : la photo y montre le bord du flacon (liseré blanc)
    rr=np.arange(r0,r1);mx[rr,c]=px0+(u[i]+1)/2*(px1-px0);my[rr,c]=py0+(rr-Yt[i])/(Ypt[i]-Yt[i])*(ppy0-py0);zone[rr,c]=1
    if upan0<=u[i]<=upan1:
        rr=np.arange(r1,r2);t=(rr-Ypt[i])/(Ypb[i]-Ypt[i]);mx[rr,c]=ppx0+(u[i]-upan0)/(upan1-upan0)*(ppx1-ppx0);my[rr,c]=ppy0+(t-0.04)/0.92*(ppy1-ppy0);zone[rr,c]=2
S=cv2.remap(ph,mx,my,cv2.INTER_AREA if False else cv2.INTER_LINEAR,borderMode=cv2.BORDER_CONSTANT,borderValue=0)
mn=S.min(2)
aw=np.clip((mn-110)/(215-110),0,1)*(zone==1)          # éléments blancs sur le rose (texte, logo, pastille)
for i,c in enumerate(xc):aw[int(Yt[i]):int(Yt[i]+0.04*(Ypt[i]-Yt[i])),c]=0   # pas de liseré en haut de l'étiquette
ap=np.clip((205-mn)/(205-120),0,1)*(zone==2)          # éléments roses du bandeau (60, gélules, badge)
lum=propre.mean(2);ombre=ndimage.gaussian_filter(lum,(X1-X0)/14)
k1=(zone==1)&rose;sh1=np.clip(ombre/np.median(ombre[k1]),0.8,1.15);k2=(zone==2);sh2=np.clip(ombre/np.median(ombre[k2]),0.85,1.1)
a0=propre.astype(int);blanc_ref=228.0   # blanc des lettres d'origine (un peu cassé par la lumière)
out=propre.copy()
out=out*(1-aw[...,None])+(blanc_ref*sh1)[...,None]*aw[...,None]
out=out*(1-ap[...,None])+(S*sh2[...,None]*0.97)*ap[...,None]
aw=cv2.GaussianBlur(aw,(0,0),0.5);np.save(os.path.join(E,'ref_betalia.npy'),np.clip(out,0,255).astype(np.uint8));np.save(os.path.join(E,'ref_zone.npy'),zone>0)
b=np.load(os.path.join(E,'propre.npy'))
import subprocess
o=subprocess.run(['ffmpeg','-v','error','-i','/home/user/amine-monteur-video-ia/travail/MYBEET/hd/net_hd.mp4','-vf','select=eq(n\\,10100)','-vsync','0','-frames:v','1','-f','rawvideo','-pix_fmt','rgb24','-'],capture_output=True).stdout
orig=np.frombuffer(o,np.uint8).reshape(H,W,3)
cv2.imwrite(os.path.join(E,'ref_betalia.png'),cv2.cvtColor(np.hstack([orig[440:960,170:560],np.clip(out,0,255).astype(np.uint8)[440:960,170:560]]),cv2.COLOR_RGB2BGR))
