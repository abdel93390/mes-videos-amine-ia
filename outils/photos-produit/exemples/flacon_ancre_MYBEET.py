# Étiquette Betalia du flacon de fin (9871-10109) ANCRÉE : la position repérée image par image tremblait (sauts de 2 px en moyenne,
# jusqu'à 45 px). Ici : positions repérées, sauts aberrants retirés (médiane glissante), trous comblés, puis lissées (Savitzky-Golay)
# avant de poser l'étiquette ; offre et « Lien ci-dessous » refaits comme avant. Sortie : fix/flacon_720.mp4 + fix/flacon.json.
import sys,os,json,subprocess,numpy as np,cv2
from scipy import ndimage
from scipy.signal import savgol_filter
from PIL import Image
sys.argv=[sys.argv[0]];import montage_hd as M
S=M.S;Z=M.Z;HD=M.HD;D=M.D;A0,A1=9871,10109
ph=Image.open(os.path.join(D,'produit','betalia_photo1_corrigee.png')).convert('RGB')
M.BET['et']=ph.crop((196,392,700,874));M.BET['bd']=ph.crop((196,874,700,1030))
F=M.images(10000,10020).astype(int);r0,r1,c0,c1=Z(60,112,40,320);b0,b1=Z(112,150);l0,l1,m0,m1=Z(518,562,95,265)
M.REF_F['n1']=float(np.median([((f[r0:r1,c0:c1,0]>150)&(f[r0:r1,c0:c1,1]<90)&(f[r0:r1,c0:c1,2]<120)).sum() for f in F]))
M.REF_F['n2']=float(np.median([M.bord_blanc(f.astype(np.float32),b0,b1,c0,c1).sum() for f in F]))
M.REF_F['n3']=float(np.median([((f[l0:l1,m0:m1,0]>200)&(f[l0:l1,m0:m1,1]>170)&(f[l0:l1,m0:m1,2]<110)).sum() for f in F]))
det=json.load(open(os.path.join(HD,'fix','flacon_det.json')))
v=np.array([det[str(k)] if det.get(str(k)) else [np.nan]*3 for k in range(A0,A1+1)],float)
N=M.images(A0,A1,os.path.join(HD,'net_hd.mp4'))
y0,xc,w=v[:,0].copy(),(v[:,1]+v[:,2])/2,v[:,2]-v[:,1]
# 1. flacon posé (9916 -> fin, zoom lent de la caméra) : médiane glissante (sauts de repérage retirés) puis lissage large
P0=9916-A0
for arr in (y0,xc,w):
    z=arr[P0:].copy();m=np.array([np.nanmedian(z[max(0,i-6):i+7]) for i in range(len(z))]);z[np.abs(z-m)>3]=np.nan
    i=np.arange(len(z));ok=~np.isnan(z);z=np.interp(i,i[ok],z[ok]);arr[P0:]=savgol_filter(z,31,3)
# 2. flacon dans la main (9884 -> 9915) : les doigts (en haut) se mêlent au rose ; on se cale sur le BAS de l'étiquette d'origine
#    (jamais caché) : bas du rose et largeur du rose dans son tiers bas, rapport hauteur/largeur pris sur le flacon posé.
def rose(img):
    z=img.astype(int);pk=(z[...,0]>105)&(z[...,1]<85)&(z[...,2]>40)&(z[...,0]-z[...,1]>60)
    peau=(z[...,0]>z[...,1]+12)&(z[...,1]>85)&(z[...,0]-z[...,1]<90)&(z[...,1]>z[...,2]-5)
    pk=ndimage.binary_opening(pk&~peau,iterations=S);lab,n=ndimage.label(ndimage.binary_closing(pk,iterations=2*S))
    if n==0:return None
    j=int(np.argmax(ndimage.sum(pk,lab,range(1,n+1))))+1;m=lab==j;ys,xs=np.nonzero(m)
    yb=ys.max();bas=m[int(yb-(yb-ys.min())*0.3):yb+1];xs2=np.nonzero(bas.any(0))[0]
    return yb,xs2.min(),xs2.max()+1
ratio=[]
for i in range(9925-A0,9960-A0):
    r=rose(N[i][300:900,150:700])
    if r:ratio.append(((r[0]+300)-y0[i])/w[i])
RT=float(np.median(ratio));print('hauteur du rose / largeur (flacon posé) :',round(RT,3))
vit=np.zeros(len(v))
for i in range(9884-A0,P0):
    r=rose(N[i][300:900,150:700])
    if not r:continue
    yb,xa,xb=r[0]+300,r[1]+150,r[2]+150;w[i]=xb-xa;xc[i]=(xa+xb)/2;y0[i]=yb-RT*w[i]
for arr in (y0,xc,w):arr[9884-A0:P0]=savgol_filter(arr[9884-A0:P0],5,1)
# 3. entrée du flacon par le bord (9883-9887) : repérage brut (flacon coupé par le bord de l'image)
i_=np.arange(len(v));a=int(i_[~np.isnan(v[:,0])].min());b=len(v)-1
print('images avec étiquette',A0+a,'à',A0+b)
def flacon_fixe(k,a_,i):
    if np.isnan(y0[i]):return
    Wl=int(round(w[i]));x0=int(round(xc[i]-w[i]/2));x1=x0+Wl;yy=int(round(y0[i]))
    o=M.flacon.__code__   # même collage que montage_hd.flacon, avec la position lissée
    hl,hb=int(round(1.075*Wl)),int(round(0.31*Wl));h=hl+hb;Hh,Ww=a_.shape[:2]
    if yy+h>=Hh or x0<0 or x1>Ww:return
    et=np.vstack([np.array(M.BET['et'].resize((Wl,hl),Image.LANCZOS)),np.array(M.BET['bd'].resize((Wl,hb),Image.LANCZOS))]).astype(np.float32)
    org=a_[yy:yy+h,x0:x1].copy();o_i=org.astype(int);rose_o=(o_i[...,0]>105)&(o_i[...,1]<85);e_i=et.astype(int);rose_e=(e_i[...,0]>150)&(e_i[...,1]<80)
    if rose_o.sum()>20 and rose_e.sum()>20:et=et*(np.median(org[rose_o],0).mean()/max(np.median(et[rose_e],0).mean(),1))
    gr=et.mean(2,keepdims=True);et=gr+(et-gr)*0.85
    sg=max(2.0*S,Wl/9);Lo=ndimage.gaussian_filter(org.mean(2),sg);Le=ndimage.gaussian_filter(et.mean(2),sg)
    rap=np.clip((Lo/np.maximum(Lo.mean(),1))/(Le/np.maximum(Le.mean(),1)),0.5,1.6);et=et*rap[...,None]+np.random.normal(0,1.5,et.shape)
    peau=(o_i[...,0]>o_i[...,1]+12)&(o_i[...,1]>85)&(o_i[...,0]-o_i[...,1]<90)&(o_i[...,1]>o_i[...,2]-5)
    mm=(~peau).astype(np.float32);mm[:,:S]=0;mm[:,-S:]=0;mm=ndimage.gaussian_filter(mm,0.8*S)
    if A0+i<9916 and 0<i<len(xc)-1 and not np.isnan(xc[i-1]):   # flacon dans la main : même flou de bougé que l'image
        dv=np.array([xc[i]-xc[i-1],y0[i]-y0[i-1]]);L=float(np.linalg.norm(dv))*0.5
        if L>1.5:
            n=int(min(L,14));u=dv/np.linalg.norm(dv);ker=np.zeros((2*n+1,2*n+1),np.float32)
            for q in np.linspace(-0.5,0.5,4*n+1):ker[int(round(n+q*n*u[1])),int(round(n+q*n*u[0]))]=1
            et=cv2.filter2D(et,-1,ker/ker.sum())
    a_[yy:yy+h,x0:x1]=org*(1-mm[...,None])+np.clip(et,0,255)*mm[...,None]
np.random.seed(1);out=[]
for i,k in enumerate(range(A0,A1+1)):
    x=N[i].astype(np.float32);M.offre(k,x);flacon_fixe(k,x,i);out.append(np.clip(x,0,255).astype(np.uint8))
W,H=M.W,M.H
p=subprocess.Popen(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}','-r','30','-i','-','-c:v','libx264','-crf','12','-preset','medium','-pix_fmt','yuv420p',os.path.join(HD,'fix','flacon_720.mp4')],stdin=subprocess.PIPE)
for o in out:p.stdin.write(o.tobytes())
p.stdin.close();p.wait();json.dump(list(range(A0,A1+1)),open(os.path.join(HD,'fix','flacon.json'),'w'))
d=np.abs(np.diff(np.stack([y0,xc,w],1)[a:b+1],axis=0));print('saut moyen après lissage (y, centre, largeur) :',d.mean(0).round(2),'max',d.max(0).round(1))
