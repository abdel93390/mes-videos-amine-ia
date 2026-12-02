"""Rallonge l'étiquette d'une photo de pot (vue de face) SANS étirer les lettres : seules des bandes vides choisies
(rose uni, blanc du panneau) sont étirées en hauteur, en douceur (interpolation), le reste de la photo est gardé tel quel.
Usage : python3 allonger_etiquette.py photo.png sortie.png --corps 220,850 --etiquette 805,1590 --ratio 1.6 \
          --bandes 1012-1048:0.43,1214-1240:0.18,1441-1459:0.39 [--fixe 592,1436,795,1600]
  corps = bords gauche/droite du pot ; etiquette = haut/bas de l'étiquette ; ratio = hauteur/largeur voulue (celle de l'étiquette du concurrent) ;
  bandes = zones vides a-b (sans lettres ni anneaux décoratifs), avec la part des rangées ajoutées ;
  fixe = boîte x0,y0,x1,y1 d'un élément qui touche une bande (ex. pastille ronde « 100 % Végane » qui monte jusqu'en haut du panneau) :
  il n'est pas étiré, il descend d'un bloc avec ce qui est sous la bande, et la place libérée au-dessus est remplie avec le blanc
  du panneau pris à gauche et à droite.
Écrit aussi <sortie>_coins.txt (rectangle de l'étiquette dans la nouvelle image).
v1 (rangées répétées + lissage en largeur) laissait des bandes visibles ; v2 étire seulement des zones déjà unies (MB1470, 02/12/2026)."""
import argparse,numpy as np,cv2
p=argparse.ArgumentParser();p.add_argument('photo');p.add_argument('sortie');p.add_argument('--corps');p.add_argument('--etiquette');p.add_argument('--ratio',type=float)
p.add_argument('--bandes');p.add_argument('--fixe',action='append',default=[]);A=p.parse_args()
im=cv2.imread(A.photo);H,W=im.shape[:2];xl,xr=map(int,A.corps.split(','));yt,yb=map(int,A.etiquette.split(','))
ajout=int(round(A.ratio*(xr-xl)-(yb-yt)))
B=sorted((int(z.split(':')[0].split('-')[0]),int(z.split(':')[0].split('-')[1]),float(z.split(':')[1])) for z in A.bandes.split(','))
n=[int(round(ajout*b)) for *_,b in B];n[-1]+=ajout-sum(n)
def carte(B,n):
    """rangée de sortie -> rangée de la photo (linéaire par morceaux)"""
    src=[0.0];dst=[0.0];dec=0
    for (a,b,*_),k in zip(B,n):src+=[a,b];dst+=[a+dec,b+dec+k];dec+=k
    src.append(H-1.0);dst.append(H-1.0+sum(n))
    return np.interp(np.arange(H+sum(n),dtype=np.float32),dst,src).astype(np.float32)
def remap(ys,x0=0,x1=W):
    mx,my=np.meshgrid(np.arange(x0,x1,dtype=np.float32),ys);return cv2.remap(im,mx,my,cv2.INTER_CUBIC,borderMode=cv2.BORDER_REPLICATE)
out=remap(carte(B,n))
for f in A.fixe:
    x0,y0,x1,y1=map(int,f.split(','))
    i=[j for j,(a,b,_) in enumerate(B) if a<=y1 and b>=y0-30][0];a,b,_=B[i];dec=sum(n[:i]);k=n[i]
    # élément (ex. pastille ronde) : dans chacune de ses colonnes, la bande est remplacée par k rangées insérées juste au-dessus de son bord haut,
    # repéré sur la photo : bord du panneau (début du blanc), puis début de la pastille (couleur) ; si elle touche le bord, bord des colonnes voisines
    m=6;xs=np.arange(x0-m,x1+m+1);e=np.full(len(xs),np.nan);c=np.full(len(xs),float(b))
    for j,x in enumerate(xs):
        z=im[y0-12:y1,x].astype(int);bl=z.min(1)>170;co=(z.max(1)-z.min(1))>90
        if bl.any():
            e[j]=y0-12+np.argmax(bl);apres=np.nonzero(co[np.argmax(bl):])[0]
            if len(apres):c[j]=min(b,e[j]+apres[0]-1)
    ok=~np.isnan(e);e=np.interp(np.arange(len(xs)),np.nonzero(ok)[0],e[ok]);c=np.where(ok,c,e+1)
    c=np.minimum(c,b).astype(int)
    yo=np.arange(H+sum(n));ys=carte(B,n)
    for j,x in enumerate(xs):
        dst0=c[j]+dec  # rangées de sortie [dst0, dst0+k) : remplies ; au-dessus : photo décalée de dec ; en dessous : décalée de dec+k
        col=np.where(yo<dst0,yo-dec,yo-dec-k).astype(np.float32);col[yo<a+dec]=ys[yo<a+dec];col[yo>=b+dec+k]=ys[yo>=b+dec+k]
        v=cv2.remap(im,np.full((len(yo),1),x,np.float32),col[:,None],cv2.INTER_CUBIC,borderMode=cv2.BORDER_REPLICATE)[:,0].astype(np.float32)
        t=(x-(x0-m-1))/(x1+m+1-(x0-m-1));v[dst0:dst0+k]=out[dst0:dst0+k,x0-m-1]*(1-t)+out[dst0:dst0+k,x1+m+1]*t
        out[:,x]=np.clip(v+0.5,0,255).astype(np.uint8)
cv2.imwrite(A.sortie,out)
open(A.sortie+'_coins.txt','w').write(f'{xl},{yt},{xr},{yb+ajout}')
print('ajout',ajout,'rangées',list(zip([f'{a}-{b}' for a,b,_ in B],n)),'; coins',f'{xl},{yt},{xr},{yb+ajout}')
