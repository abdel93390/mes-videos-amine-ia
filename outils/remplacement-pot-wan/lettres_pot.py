"""Masque des lettres (blanches/claires) écrites par l'IA À L'INTÉRIEUR de l'étiquette rose du pot (zone = masque_pots)."""
import numpy as np, cv2
def remplir_trous(m):
    h,w=m.shape; f=m.copy(); ff=np.zeros((h+2,w+2),np.uint8); inv=(1-f).astype(np.uint8)
    # trous = régions non roses qui ne touchent pas le bord
    n,lab,st,_=cv2.connectedComponentsWithStats(inv)
    bordure=set(np.unique(np.concatenate([lab[0],lab[-1],lab[:,0],lab[:,-1]])))
    trous=np.isin(lab,[i for i in range(1,n) if i not in bordure])
    return trous
def masque_lettres(f, zone, fermer=11):
    L=cv2.cvtColor(f,cv2.COLOR_BGR2LAB).astype(np.float32); a=L[...,1]-128;b=L[...,2]-128; C=np.hypot(a,b); ang=np.degrees(np.arctan2(b,a))
    rose=((a>15)&(ang>-25)&(ang<35)&(zone>0)).astype(np.uint8)
    ferme=cv2.morphologyEx(rose,cv2.MORPH_CLOSE,cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(fermer,fermer)))
    dedans=(ferme>0)|remplir_trous(ferme)
    lettres=dedans&(rose==0)&(L[...,0]>110)
    lettres=cv2.morphologyEx(lettres.astype(np.uint8),cv2.MORPH_OPEN,np.ones((2,2),np.uint8))
    return cv2.dilate(lettres,cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(7,7)))

def masque_bloc_texte(f, zone, fermer=11, elargir=31):
    """tout le bloc de texte de l'étiquette (lettres + espaces entre elles), sans toucher aux bords de l'étiquette"""
    L=cv2.cvtColor(f,cv2.COLOR_BGR2LAB).astype(np.float32); a=L[...,1]-128;b=L[...,2]-128; ang=np.degrees(np.arctan2(b,a))
    rose=((a>15)&(ang>-25)&(ang<35)&(zone>0)).astype(np.uint8)
    ferme=cv2.morphologyEx(rose,cv2.MORPH_CLOSE,cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(fermer,fermer)))
    dedans=((ferme>0)|remplir_trous(ferme)).astype(np.uint8)
    interieur=cv2.erode(dedans,cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(15,15)))
    lettres=(dedans>0)&(rose==0)&(L[...,0]>100)
    lettres=cv2.morphologyEx(lettres.astype(np.uint8),cv2.MORPH_OPEN,np.ones((2,2),np.uint8))
    bloc=cv2.morphologyEx(lettres,cv2.MORPH_CLOSE,cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(elargir,elargir)))
    bloc=cv2.dilate(bloc,cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(9,9)))
    return (bloc&interieur)|cv2.dilate(lettres,np.ones((5,5),np.uint8))&interieur
