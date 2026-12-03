"""Remplace la pastille « Complément alimentaire » mal écrite par GPT Image 2 par celle de la vraie photo (couleurs calées)."""
import cv2,numpy as np,sys
g=cv2.imread(sys.argv[1]);p=cv2.imread(sys.argv[2]);zone=[int(v) for v in sys.argv[3].split(',')];pz=[int(v) for v in sys.argv[4].split(',')]
def pastille(img,x0,y0,x1,y1):
    c=img[y0:y1,x0:x1];hsv=cv2.cvtColor(c,cv2.COLOR_BGR2HSV)
    blanc=((hsv[...,1]<70)&(hsv[...,2]>170)).astype(np.uint8)
    blanc=cv2.morphologyEx(blanc,cv2.MORPH_CLOSE,np.ones((5,5),np.uint8))
    n,lab,st,_=cv2.connectedComponentsWithStats(blanc);i=1+np.argmax(st[1:,4]);x,y,w,h=st[i,:4]
    return x0+x,y0+y,w,h
gx,gy,gw,gh=pastille(g,*zone);px,py,pw,ph=pastille(p,*pz);print('gpt',gx,gy,gw,gh,'photo',px,py,pw,ph)
src=p[py:py+ph,px:px+pw];dst=g[gy:gy+gh,gx:gx+gw]
s=cv2.resize(src,(gw,gh),interpolation=cv2.INTER_AREA).astype(np.float32)
def niveaux(c):
    hsv=cv2.cvtColor(c.astype(np.uint8),cv2.COLOR_BGR2HSV);b=(hsv[...,1]<60)&(hsv[...,2]>170);t=hsv[...,1]>90
    return c[b].mean(0),c[t].mean(0) if t.sum()>5 else c[~b].mean(0)
sb,st_=niveaux(s);db,dt=niveaux(dst.astype(np.float32))
a=(db-dt)/np.maximum(sb-st_,1);o=db-a*sb;out=np.clip(s*a+o,0,255)
m=np.zeros((gh,gw),np.float32);r=gh//2;cv2.rectangle(m,(r,0),(gw-r,gh),1,-1);cv2.circle(m,(r,r),r,1,-1);cv2.circle(m,(gw-r,r),r,1,-1)
m=cv2.GaussianBlur(m,(0,0),1.0)[...,None]
g[gy:gy+gh,gx:gx+gw]=np.clip(dst*(1-m)+out*m,0,255).astype(np.uint8)
cv2.imwrite(sys.argv[5],g)
cv2.imwrite(sys.argv[5].replace('.png','_pastille.png'),cv2.resize(g[gy-30:gy+gh+30,gx-30:gx+gw+30],None,fx=3,fy=3,interpolation=cv2.INTER_CUBIC))
