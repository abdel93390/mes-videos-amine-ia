"""Ramène le rose (pâle) de l'étiquette rendue par l'IA au rose de la marque, sans toucher aux gélules, fermeture éclair, bracelets.
Fonctions : masque_pots(img_bgr) -> masque float (0..1) des étiquettes ; recolorer(img_bgr, masque, cible=(62,14), Lcible=104)"""
import numpy as np, cv2

def _lab(f): 
    L=cv2.cvtColor(f,cv2.COLOR_BGR2LAB).astype(np.float32); return L[...,0],L[...,1]-128,L[...,2]-128

def masque_pots(f, info=False, blanc_min=0.075, aire_min=250):
    s=0.5; g=cv2.resize(f,None,fx=s,fy=s,interpolation=cv2.INTER_AREA)
    L,a,b=_lab(g); C=np.hypot(a,b); ang=np.degrees(np.arctan2(b,a))
    rose=((a>8)&(ang>-25)&(ang<35)&(C>10)).astype(np.uint8)
    rose=cv2.morphologyEx(rose,cv2.MORPH_OPEN,np.ones((3,3),np.uint8))
    ferme=cv2.morphologyEx(rose,cv2.MORPH_CLOSE,cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(15,15)))
    blanc=(L>165)&(C<12)
    n,lab,st,_=cv2.connectedComponentsWithStats(ferme); M=np.zeros(ferme.shape,np.uint8); det=[]
    for i in range(1,n):
        if st[i,cv2.CC_STAT_AREA]<aire_min: continue
        x,y,w,h=st[i,:4]
        pts=cv2.findNonZero((lab==i).astype(np.uint8)); hull=cv2.convexHull(pts)
        H=np.zeros_like(M); cv2.fillConvexPoly(H,hull,1)
        fb=(blanc&(H>0)).sum()/max(1,H.sum()); plein=st[i,cv2.CC_STAT_AREA]/max(1,H.sum())
        ok=fb>=blanc_min and plein>0.45
        det.append((i,int(st[i,cv2.CC_STAT_AREA]),round(fb,3),round(plein,2),ok,(int(x/s),int(y/s),int(w/s),int(h/s))))
        if ok: M|=H
    M=cv2.dilate(M,np.ones((5,5),np.uint8))
    M=cv2.resize(M.astype(np.float32),(f.shape[1],f.shape[0]),interpolation=cv2.INTER_LINEAR)
    M=cv2.GaussianBlur(M,(0,0),3)
    return (M,det) if info else M

def recolorer(f, M, cible=(62.0,14.0), Lcible=104.0, Cmax=75.0):
    if M.max()<0.01: return f
    Lab=cv2.cvtColor(f,cv2.COLOR_BGR2LAB).astype(np.float32); L,a,b=Lab[...,0],Lab[...,1]-128,Lab[...,2]-128
    C=np.hypot(a,b); ang=np.degrees(np.arctan2(b,a))
    sel=(M>0.5)&(a>8)&(ang>-25)&(ang<35)&(C>12)
    if sel.sum()<50: return f
    P=np.array([np.median(a[sel]),np.median(b[sel])]); nP=np.linalg.norm(P); Pu=P/nP; LP=np.median(L[sel])
    proj=(a*Pu[0]+b*Pu[1])/nP                          # 0 = blanc, 1 = rose de l'IA
    cosv=(a*Pu[0]+b*Pu[1])/np.maximum(C,1e-3)
    porte=np.clip((cosv-0.55)/0.3,0,1)*np.clip((C-2)/6,0,1)
    al=np.clip(proj,0,1.6)
    T=np.array(cible,np.float32)
    na=al*T[0]; nb=al*T[1]; nC=np.hypot(na,nb); k=np.where(nC>Cmax,Cmax/np.maximum(nC,1e-3),1); na*=k; nb*=k
    dL=-max(0.0,0.6*(LP-Lcible))*np.clip(al,0,1)
    w=M*porte
    out=np.stack([L+w*dL, 128+a+w*(na-a), 128+b+w*(nb-b)],-1)
    return cv2.cvtColor(np.clip(out,0,255).astype(np.uint8),cv2.COLOR_LAB2BGR)
