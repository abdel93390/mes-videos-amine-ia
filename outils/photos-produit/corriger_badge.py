"""Remplace le badge rond « 100% végan » mal écrit par GPT Image 2 par celui de la vraie photo :
ellipse du badge GPT mesurée (fitEllipse), badge de la photo déformé dessus (taille, inclinaison), couleurs calées.
Usage : corriger_badge.py gpt.png photo.jpg x0,y0,x1,y1(zone badge gpt) x0,y0,x1,y1(zone badge photo) sortie.png"""
import cv2,numpy as np,sys
g=cv2.imread(sys.argv[1]);p=cv2.imread(sys.argv[2]);zg=[int(v) for v in sys.argv[3].split(',')];zp=[int(v) for v in sys.argv[4].split(',')]
def ellipse(im,z):
    x0,y0,x1,y1=z;h=cv2.cvtColor(im[y0:y1,x0:x1],cv2.COLOR_BGR2HSV)
    r=((h[...,0]>=140)&(h[...,1]>90)&(h[...,2]>90)).astype(np.uint8)
    n,l,st,_=cv2.connectedComponentsWithStats(r);k=1+np.argmax(st[1:,4]);r=(l==k).astype(np.uint8)
    c=max(cv2.findContours(r,cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_NONE)[0],key=cv2.contourArea)
    (cx,cy),(a,b),ang=cv2.fitEllipse(c);return (cx+x0,cy+y0),(a,b),ang
(gx,gy),(ga,gb),gang=ellipse(g,zg);(px,py),(pa,pb),pang=ellipse(p,zp);print('gpt',(gx,gy),(ga,gb),gang,'photo',(px,py),(pa,pb),pang)
pr=(pa+pb)/4
# photo (cercle) -> ellipse GPT : rotation(ang) . échelle(a/2r, b/2r) . rotation(-ang)
t=np.deg2rad(gang);Rm=np.array([[np.cos(t),-np.sin(t)],[np.sin(t),np.cos(t)]]);Sm=np.diag([ga/(2*pr),gb/(2*pr)])
A=Rm@Sm@Rm.T;Mx=np.hstack([A,(np.array([gx,gy])-A@np.array([px,py]))[:,None]]).astype(np.float32)
s=cv2.warpAffine(p,Mx,(g.shape[1],g.shape[0]),flags=cv2.INTER_AREA).astype(np.float32)
m=np.zeros(g.shape[:2],np.float32);cv2.ellipse(m,((gx,gy),(ga+5,gb+5),gang),1,-1);m=cv2.GaussianBlur(m,(0,0),1.0)[...,None]
z=(m[...,0]>0.01);mi=np.zeros(g.shape[:2],np.uint8);cv2.ellipse(mi,((gx,gy),(ga-2,gb-2),gang),1,-1);zi=mi>0
def niveaux(c,zz):
    hsv=cv2.cvtColor(c.astype(np.uint8),cv2.COLOR_BGR2HSV);b=(hsv[...,1]<50)&(hsv[...,2]>170)&zz;t=(hsv[...,1]>120)&(hsv[...,0]>=140)&zz
    return c[b].mean(0),c[t].mean(0)
gf=g.astype(np.float32);sb,sr=niveaux(s,zi);db,dr=niveaux(gf,zi)
a_=(db-dr)/np.maximum(sb-sr,1);o=db-a_*sb;out=np.clip(s*a_+o,0,255)
g=np.clip(gf*(1-m)+out*m,0,255).astype(np.uint8);cv2.imwrite(sys.argv[5],g)
x,y=int(gx),int(gy);cv2.imwrite(sys.argv[5].replace('.png','_badge.png'),cv2.resize(g[y-110:y+110,x-110:x+110],None,fx=2.5,fy=2.5,interpolation=cv2.INTER_CUBIC))
