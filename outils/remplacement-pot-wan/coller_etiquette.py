"""Pose la vraie étiquette (photo) sur le pot rendu par l'IA quand la mise en page de l'IA suit celle de la photo.
H0 : photo -> image de référence (points correspondants) ; suivi : coins suivis par ECC (config « cles », coordonnées 360)
Couleur : chaque pixel de la photo = mélange blanc/rose -> mêmes blanc/rose que la scène ; lumière (ombre du pot) de la scène ; doigts devant."""
import numpy as np, cv2, json

class Colleur:
    def __init__(self, photo_lut, poly_photo, pts_photo, pts_ref, ref, suivi_json, plan, flou=0.0, plume=3.0):
        self.plume=plume
        self.ph=photo_lut.astype(np.float32); self.poly=np.array(poly_photo,np.float32); self.flou=flou
        A,_=cv2.estimateAffine2D(np.array(pts_photo,np.float32),np.array(pts_ref,np.float32),method=cv2.LMEDS); H0=np.vstack([A,[0,0,1]])
        self.res=np.abs(cv2.transform(np.array(pts_photo,np.float32)[None],A)[0]-np.array(pts_ref,np.float32)).max()
        self.H0=H0
        C=json.load(open(suivi_json)); pl=[p for p in C['plans'] if p['images']==plan][0]
        self.Q={k:np.array(q,np.float32)*3 for k,q in pl['cles']}; self.ref=ref
        self.ech=np.sqrt(abs(np.linalg.det(H0[:2,:2])))
        s=max(0.3,0.5/max(self.ech,1e-3)-0.3) if self.ech<1 else 0
        self.phb=cv2.GaussianBlur(self.ph,(0,0),s) if s>0 else self.ph
    def H(self,i): return cv2.getPerspectiveTransform(self.Q[self.ref],self.Q[i])@self.H0
    def poser(self,f,i,debug=False):
        if i not in self.Q: return f
        Hh,W=f.shape[:2]; Hm=self.H(i)
        wp=cv2.warpPerspective(self.phb,Hm,(W,Hh),flags=cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE)
        if self.flou>0: wp=cv2.GaussianBlur(wp,(0,0),self.flou)
        m=np.zeros((Hh,W),np.uint8); cv2.fillConvexPoly(m,cv2.perspectiveTransform(self.poly[None],Hm)[0].astype(np.int32),1)
        m=cv2.erode(m,np.ones((7,7),np.uint8)); mb=m>0
        if mb.sum()<100: return f
        Lf=cv2.cvtColor(f,cv2.COLOR_BGR2LAB).astype(np.float32); Lp=cv2.cvtColor(np.clip(wp,0,255).astype(np.uint8),cv2.COLOR_BGR2LAB).astype(np.float32)
        def classes(L):
            a=L[...,1]-128;b=L[...,2]-128;C=np.hypot(a,b)
            return mb&(a>20)&(L[...,0]>40), mb&(L[...,0]>165)&(C<12)
        pf,wf=classes(Lf); pp,wpm=classes(Lp)
        if pf.sum()<50 or pp.sum()<50: return f
        Pf,Pp=np.median(Lf[pf],0),np.median(Lp[pp],0)
        Wf=np.median(Lf[wf],0) if wf.sum()>50 else np.array([235,128,128],np.float32); Wp=np.median(Lp[wpm],0) if wpm.sum()>50 else np.array([245,128,128],np.float32)
        ab=Lp[...,1:]-128; Pab=Pp[1:]-128
        al=np.clip((ab@Pab)/max(Pab@Pab,1e-3),0,1)[...,None]
        new=Lp+(1-al)*(Wf-Wp)+al*(Pf-Pp)
        # lumière de la scène (ombre du pot), séparément sur le rose et sur le blanc
        sig=max(8,0.06*np.sqrt(mb.sum()))
        def ombre(c,ref):
            cm=cv2.erode(c.astype(np.uint8),np.ones((5,5),np.uint8)).astype(np.float32); n=cv2.GaussianBlur(cm,(0,0),sig); s=cv2.GaussianBlur(Lf[...,0]*cm,(0,0),sig)
            return np.where(n>0.05,s/np.maximum(n,1e-3)-ref,0)
        dL=(1-al[...,0])*ombre(wf,Wf[0])+al[...,0]*ombre(pf,Pf[0])
        new[...,0]+=0.9*dL
        nb=cv2.cvtColor(np.clip(new,0,255).astype(np.uint8),cv2.COLOR_LAB2BGR).astype(np.float32)
        fi=f.astype(np.int16); B_,G_,R_=fi[...,0],fi[...,1],fi[...,2]
        doigts=(((G_-B_>6)&(R_-B_>14)&(R_>60)&(R_-G_<40))|((Lf[...,2]-128>5)&(Lf[...,1]-128<12)&(Lf[...,0]>90))).astype(np.uint8)
        doigts=cv2.morphologyEx(doigts,cv2.MORPH_OPEN,cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(5,5)))
        n_,lab_,st_,_=cv2.connectedComponentsWithStats(doigts); gk=np.zeros(n_,bool); gk[1:]=st_[1:,4]>=150
        # un doigt vient du bord : il touche l'extérieur de l'étiquette (les lettres de l'IA, à l'intérieur, ne comptent pas)
        bord=(cv2.dilate(m,np.ones((15,15),np.uint8))>0)&~mb
        touche=np.zeros(n_,bool); touche[np.unique(lab_[bord&(doigts>0)])]=True; gk&=touche
        doigts=cv2.dilate(gk[lab_].astype(np.uint8),np.ones((5,5),np.uint8))
        al_m=cv2.GaussianBlur((mb&(doigts==0)).astype(np.float32),(0,0),self.plume)[...,None]
        out=np.clip(f*(1-al_m)+nb*al_m,0,255).astype(np.uint8)
        return (out,doigts,m) if debug else out
