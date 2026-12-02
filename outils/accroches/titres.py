"""Accroche (carte blanche, texte foncé, mot clé en rose marque) et bandeau d'offre (pilule rose, texte blanc), en RGBA 1080x1920."""
from PIL import Image, ImageDraw, ImageFont, ImageFilter
F='/usr/share/fonts/opentype/inter/'
ROSE=(216,27,96); NOIR=(20,20,24)

def _mots(ligne):
    # « *mot* » = mot en rose
    out=[]
    for m in ligne.split(' '):
        out.append((m.strip('*'), m.startswith('*')))
    return out

def accroche(lignes, y_haut=330, taille=80, W=1080, H=1920):
    f=ImageFont.truetype(F+'InterDisplay-ExtraBold.otf', taille)
    esp=f.getlength(' '); hl=int(taille*1.18)
    larg=[sum(f.getlength(m) for m,_ in _mots(l))+esp*(len(_mots(l))-1) for l in lignes]
    pad_x, pad_y = 44, 30
    bw=int(max(larg))+2*pad_x; bh=hl*len(lignes)+2*pad_y-int(taille*0.12)
    x0=(W-bw)//2; y0=y_haut
    im=Image.new('RGBA',(W,H),(0,0,0,0))
    # ombre douce
    om=Image.new('RGBA',(W,H),(0,0,0,0)); ImageDraw.Draw(om).rounded_rectangle([x0+4,y0+10,x0+bw+4,y0+bh+10],radius=34,fill=(0,0,0,110))
    im=Image.alpha_composite(im, om.filter(ImageFilter.GaussianBlur(14)))
    d=ImageDraw.Draw(im); d.rounded_rectangle([x0,y0,x0+bw,y0+bh],radius=34,fill=(255,255,255,245))
    y=y0+pad_y-int(taille*0.06)
    for l,L in zip(lignes,larg):
        x=(W-L)/2
        for m,rose in _mots(l):
            d.text((x,y),m,font=f,fill=ROSE if rose else NOIR); x+=f.getlength(m)+esp
        y+=hl
    return im

def bandeau(texte, y_haut=330, taille=58, W=1080, H=1920):
    f=ImageFont.truetype(F+'InterDisplay-Black.otf', taille)
    L=f.getlength(texte); pad_x,pad_y=46,24
    bw=int(L)+2*pad_x; bh=int(taille*1.05)+2*pad_y
    x0=(W-bw)//2; y0=y_haut
    im=Image.new('RGBA',(W,H),(0,0,0,0))
    om=Image.new('RGBA',(W,H),(0,0,0,0)); ImageDraw.Draw(om).rounded_rectangle([x0+3,y0+8,x0+bw+3,y0+bh+8],radius=bh//2,fill=(0,0,0,120))
    im=Image.alpha_composite(im, om.filter(ImageFilter.GaussianBlur(12)))
    d=ImageDraw.Draw(im); d.rounded_rectangle([x0,y0,x0+bw,y0+bh],radius=bh//2,fill=ROSE+(255,),outline=(255,255,255,255),width=5)
    d.text(((W-L)/2,y0+pad_y-int(taille*0.08)),texte,font=f,fill=(255,255,255))
    return im

def animer(calque, k, n_entree=6, n_sortie=6, n_total=None, entree=True):
    """Calque à l'image k : petit « pop » (0,85 -> 1) à l'entrée, fondu à la sortie."""
    import numpy as np
    a=1.0; s=1.0
    if entree and k<n_entree:
        p=(k+1)/n_entree; s=0.85+0.15*(1-(1-p)**3); a=min(1,p*1.5)
    if n_total is not None and k>=n_total-n_sortie:
        a=min(a,(n_total-k)/n_sortie)
    c=calque
    if s!=1.0:
        bb=c.getbbox(); cx=(bb[0]+bb[2])/2; cy=(bb[1]+bb[3])/2
        cr=c.crop(bb); w,h=cr.size; cr=cr.resize((max(1,int(w*s)),max(1,int(h*s))),Image.LANCZOS)
        c=Image.new('RGBA',calque.size,(0,0,0,0)); c.paste(cr,(int(cx-cr.size[0]/2),int(cy-cr.size[1]/2)))
    if a<1.0:
        r,g,b,al=c.split(); al=al.point(lambda v:int(v*a)); c=Image.merge('RGBA',(r,g,b,al))
    return c
