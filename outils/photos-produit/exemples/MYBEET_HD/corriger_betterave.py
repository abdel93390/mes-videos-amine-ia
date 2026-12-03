"""Exemple (MYBEET HD, 03/12/2026) : corriger UN mot mal écrit par l IA sur une étiquette, sans repayer Kie.
GPT Image 2 avait écrit « DE BBETERAVE » au lieu de « DE BETTERAVE » sur un flacon couché ; lui demander de corriger le mot
a donné pire (« alimeetaire », « végaн »). Méthode : image tournée pour avoir le texte à l horizontale (rotate 90 puis 12,5 °),
lettres repérées (morceaux blancs), la lettre cassée effacée (fond rose lissé), « BET » rapproché et un « T » copié, le bloc
resserré de 8 % pour tenir dans la place, puis seule la zone retouchée est recollée. Les numéros de lettres (38, 43, 52…) sont
propres à cette image : les relire sur la planche des morceaux avant de réutiliser. Ne pas filtrer les lettres par saturation
(bords roses coupés) ; ne pas déplacer les lettres à l ombre d un doigt (bas coupé)."""
import numpy as np
from PIL import Image
from scipy import ndimage
SRC='sorties/kie_14396_v2_bbeterave.png'
full=np.asarray(Image.open(SRC).convert('RGB').rotate(90,expand=True),np.float32)
Y0,X0=950,1000;Z=full[Y0:Y0+300,X0:X0+650].copy();ANG=12.5
rot=lambda A,a:np.stack([ndimage.rotate(A[...,c],a,reshape=False,order=3,mode='nearest') for c in range(3)],-1)
D=rot(Z,ANG);lum=D.mean(-1);sat=D.max(-1)-D.min(-1);wh=(lum>170)&(sat<90)
lab,n=ndimage.label(wh)
DGL,E1,BAR,B,GAR,E2,T,E3=38,43,103,52,61,63,64,60
textall=ndimage.binary_dilation((lum>150)&(sat<110),iterations=3)
# fond : rose lissé pris hors de tout texte
ok=(~textall).astype(np.float32);s=7
bg=np.stack([ndimage.gaussian_filter(D[...,c]*ok,s) for c in range(3)],-1)/np.maximum(ndimage.gaussian_filter(ok,s)[...,None],1e-3)
blum=bg.mean(-1)
def alpha(ids):
    m=ndimage.binary_dilation(np.isin(lab,ids),iterations=3)
    w=np.percentile(lum[np.isin(lab,ids)],90)
    return np.clip((lum-blum)/(w-blum+1e-3),0,1)*m*(D[...,1]<D[...,2]+15),w
def box(ids):
    ys,xs=np.where(np.isin(lab,ids));return xs.min(),xs.max()+1,ys.min(),ys.max()+1
out=D.copy()
efface=ndimage.binary_dilation(np.isin(lab,[B,GAR,E2,T]),iterations=4)
out[efface]=bg[efface]
blanc=np.median(D[np.isin(lab,[E2,T,E3])],0)
def poser(ids,new_left,sx=1.0,dy=0):
    global out
    a,_=alpha(ids);x0,x1,y0,y1=box(ids);x0-=3;x1+=3;y0-=3;y1+=3
    p=a[y0:y1,x0:x1];h,w=p.shape;nw=max(1,int(round(w*sx)))
    p=np.asarray(Image.fromarray((p*255).astype(np.uint8)).resize((nw,h),Image.LANCZOS),np.float32)/255
    X=int(round(new_left))-3;Yp=y0+dy
    reg=out[Yp:Yp+h,X:X+nw];al=p[...,None]
    out[Yp:Yp+h,X:X+nw]=reg*(1-al)+blanc*al
    return X+3,X+nw-3
# positions d'origine
bx={k:box([k])[:2] for k in [DGL,E1,B,E2,T,E3]}
print(bx)
G=2.5;e3l=bx[E3][0];left=bx[E1][1]+9
nat=sum(bx[k][1]-bx[k][0] for k in [B,E2,T,T]);SX=(e3l-G-left-3*G)/nat
wT=(bx[T][1]-bx[T][0])*SX;wE=(bx[E2][1]-bx[E2][0])*SX;wB=(bx[B][1]-bx[B][0])*SX
t2=e3l-G-wT;t1=t2-G-wT;e2=t1-G-wE;b=e2-G-wB
print('SX',round(SX,3),'B gauche',round(b,1))
poser([B],b,SX);poser([E2],e2,SX);poser([T],t1,SX);poser([T],t2,SX)
# retour à l'image : seulement la zone retouchée
chg=(np.abs(out-D).sum(-1)>3).astype(np.float32);chg=ndimage.binary_dilation(chg>0,iterations=4).astype(np.float32)
back=rot(out,-ANG);mk=ndimage.gaussian_filter(ndimage.rotate(chg,-ANG,reshape=False,order=1),1.5)[...,None]
mk=np.clip(mk*1.5,0,1)
Z2=Z*(1-mk)+back*mk
full[Y0:Y0+300,X0:X0+650]=Z2
res=Image.fromarray(np.clip(full,0,255).astype(np.uint8)).rotate(-90,expand=True)
res.save('sorties/kie_14396.png')
v=Image.fromarray(np.clip(np.concatenate([D[100:200],out[100:200]],0),0,255).astype(np.uint8)).crop((40,0,460,200));v=v.resize((v.width*3,v.height*3))
v.save('/tmp/claude-0/-home-user/c1c1c0bf-2e27-5e33-93f6-65aad080a2dd/scratchpad/betterave_avant_apres.jpg',quality=92)
