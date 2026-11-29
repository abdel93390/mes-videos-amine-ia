# Écran de fin façon modèle de l'élève (29/11/2026) : pastilles pleines au lieu de textes posés sur l'image.
# « 2 ACHETÉS + 1 OFFERT » blanc sur pastille rose, « GARANTIE 90 JOURS » noir sur pastille blanche, « Lien ci-dessous » noir sur
# pastille jaune + flèche rose vers le bas. Polices Inter (OFL). Apparition au rythme des textes d'origine (mêmes mesures que montage_hd.offre).
import numpy as np
from scipy import ndimage
from PIL import Image,ImageDraw,ImageFont,ImageFilter
IN='/usr/share/fonts/opentype/inter/'
def _txt(t,font,col,serre=1.0):
    f=ImageFont.truetype(IN+font,font.size if hasattr(font,'size') else 10) if False else font
    bb=f.getbbox(t);w,h=bb[2]-bb[0]+8,bb[3]-bb[1]+8;im=Image.new('RGBA',(w,h),(0,0,0,0));ImageDraw.Draw(im).text((4-bb[0],4-bb[1]),t,font=f,fill=col)
    return im.resize((max(1,int(w*serre)),h),Image.LANCZOS) if serre!=1 else im
def pastille(W,H,cx,cy,t,font,col_txt,col_fond,haut,contour=None,serre=1.0,marge=40,alpha=1.0,largeur_max=None):
    tx=_txt(t,font,col_txt,serre);w=tx.width+2*marge
    if largeur_max and w>largeur_max:tx=tx.resize((largeur_max-2*marge,tx.height),Image.LANCZOS);w=largeur_max
    cal=Image.new('RGBA',(W,H),(0,0,0,0));x0,y0=int(cx-w/2),int(cy-haut/2)
    om=Image.new('RGBA',(W,H),(0,0,0,0));ImageDraw.Draw(om).rounded_rectangle([x0+3,y0+6,x0+w+3,y0+haut+6],radius=haut//2,fill=(0,0,0,90))
    cal=Image.alpha_composite(cal,om.filter(ImageFilter.GaussianBlur(6)))
    d=ImageDraw.Draw(cal)
    if contour:d.rounded_rectangle([x0-contour[0],y0-contour[0],x0+w+contour[0],y0+haut+contour[0]],radius=haut//2+contour[0],fill=contour[1]+(255,))
    d.rounded_rectangle([x0,y0,x0+w,y0+haut],radius=haut//2,fill=col_fond+(255,))
    cal.alpha_composite(tx,(int(cx-tx.width/2),int(cy-tx.height/2)))
    if alpha<1:a=np.array(cal);a[...,3]=(a[...,3]*alpha).astype(np.uint8);cal=Image.fromarray(a)
    return cal
def fleche(W,H,cx,cy,taille,col,alpha=1.0):
    cal=Image.new('RGBA',(W,H),(0,0,0,0));d=ImageDraw.Draw(cal);t=taille
    pts=[(cx-0.22*t,cy-0.6*t),(cx+0.22*t,cy-0.6*t),(cx+0.22*t,cy),(cx+0.55*t,cy),(cx,cy+0.6*t),(cx-0.55*t,cy),(cx-0.22*t,cy)]
    d.polygon(pts,fill=(255,255,255,255));d.line(pts+[pts[0]],fill=(255,255,255,255),width=6,joint='curve');d.polygon(pts,fill=col+(255,))
    if alpha<1:a=np.array(cal);a[...,3]=(a[...,3]*alpha).astype(np.uint8);cal=Image.fromarray(a)
    return cal
def fin_offre(k,a,M):
    if k<9871:return
    S=M.S;Z=M.Z;H,W=a.shape[:2]
    y0,y1,x0,x1=Z(60,112,40,320);z=a[y0:y1,x0:x1].astype(int)
    rouge=(z[...,0]>150)&(z[...,1]<90)&(z[...,2]<120);yb0,yb1=Z(112,150);blanc=M.bord_blanc(a,yb0,yb1,x0,x1)
    n1=rouge.sum();n2=blanc.sum()
    ly0,ly1,lx0,lx1=Z(518,562,95,265);zl=a[ly0:ly1,lx0:lx1].astype(int);jaune=(zl[...,0]>200)&(zl[...,1]>170)&(zl[...,2]<110);n3=jaune.sum()
    q=S*S;cal=Image.new('RGBA',(W,H),(0,0,0,0))
    if n1>40*q or n2>40*q:
        m=np.zeros((H,W),bool);m[y0:y1,x0:x1]=ndimage.binary_dilation(rouge,iterations=4*S);m[yb0:yb1,x0:x1]|=ndimage.binary_dilation(blanc,iterations=4*S)
        M.remplit(a,m,4.0*S)
        if n1>40*q:cal.alpha_composite(pastille(W,H,W/2,Z(84)[0],'2 ACHETÉS + 1 OFFERT',ImageFont.truetype(IN+'Inter-Black.otf',58),(255,255,255),(214,26,92),88,contour=(3,(255,255,255)),serre=0.86,marge=34,alpha=min(1,n1/M.REF_F['n1']),largeur_max=W-24))
        if n2>40*q:cal.alpha_composite(pastille(W,H,W/2,Z(124)[0],'GARANTIE 90 JOURS',ImageFont.truetype(IN+'Inter-ExtraBold.otf',41),(15,15,15),(255,255,255),64,serre=0.95,marge=34,alpha=min(1,n2/M.REF_F['n2'])))
    if n3>30*q:
        m=np.zeros((H,W),bool);m[ly0:ly1,lx0:lx1]=ndimage.binary_dilation(jaune,iterations=3*S);M.remplit(a,m,3.0*S)
        al=min(1,n3/M.REF_F['n3'])
        cal.alpha_composite(pastille(W,H,W/2,1110,'Lien ci-dessous',ImageFont.truetype(IN+'Inter-ExtraBold.otf',46),(15,15,15),(255,214,0),74,serre=0.95,marge=34,alpha=al))
        cal.alpha_composite(fleche(W,H,W/2,1195,72,(214,26,92),alpha=al))
    c=np.asarray(cal).astype(np.float32);al=c[...,3:4]/255;a[:]=a*(1-al)+c[...,:3]*al
