"""Fabrique une étiquette PROPRE (comme le fichier d'un imprimeur) à partir de la photo du produit, puis l'enroule sur un flacon.
Pourquoi : coller un morceau de photo (déjà éclairé, arrondi, en petite définition) donne une étiquette floue et « mal fabriquée » ;
une étiquette redessinée à plat (fond uni, lettres nettes) puis enroulée comme sur un cylindre ressemble à celle du concurrent.
Usage :
  1) dérouler l'étiquette de la photo pour la mesurer :
     ~/.cache/sr/env/bin/python fabriquer_etiquette.py derouler <photo.png> <sortie_deroulee.png> --corps 203,694 --etiquette 385,1027 [--k 3 --degres 88]
     (corps = bords gauche/droit du flacon sur la photo, etiquette = haut/bas de l'étiquette ; une grille est écrite à côté)
  2) écrire le plan de l'étiquette (JSON, coordonnées de l'image déroulée ; exemple : exemple_betalia.json) et la dessiner :
     ~/.cache/sr/env/bin/python fabriquer_etiquette.py dessiner <plan.json> <etiquette_plate.png>
  3) l'enrouler sur le flacon (image au format de la photo, à donner à etiquette_en_main.py avec --coins-photo 0,0,<largeur>,<hauteur> --propre) :
     ~/.cache/sr/env/bin/python fabriquer_etiquette.py enrouler <etiquette_plate.png> <etiquette_enroulee.png> [--degres 88]
Éléments du plan : fond, anneaux (cercles décoratifs), rect (rectangle arrondi), cercle, texte (ajusté exactement à sa boîte mesurée ;
« graisse » -3..3 pour des lettres plus fines ou plus grasses ; mesurer chaque mot séparément si les espaces diffèrent),
icone (dessin repris de l'image déroulée par seuil, contours lissés, recoloré). Police : outils/polices (Poppins-Bold par défaut)."""
import sys,os,json,argparse,numpy as np,cv2
from PIL import Image,ImageDraw,ImageFont
ICI=os.path.dirname(os.path.abspath(__file__));POLICES=os.path.join(ICI,'..','polices')

def derouler(A):
    P=np.asarray(Image.open(A.photo).convert('RGB')).astype(np.float32)
    xl,xr=map(float,A.corps.split(','));yt,yb=map(float,A.etiquette.split(','));cx,R=(xl+xr)/2,(xr-xl)/2;k=A.k
    Hf=int((yb-yt)*k);Wf=int(2*R*np.radians(A.degres)*k)
    u=(np.arange(Wf)-Wf/2)/k;x=cx+R*np.sin(u/R);y=yt+np.arange(Hf)/k
    mx,my=np.meshgrid(x.astype(np.float32),y.astype(np.float32));D=np.clip(cv2.remap(P,mx,my,cv2.INTER_CUBIC),0,255).astype(np.uint8)
    Image.fromarray(D).save(A.sortie);im=Image.fromarray(D);d=ImageDraw.Draw(im)
    for xx in range(0,Wf,100):d.line([(xx,0),(xx,Hf)],fill=(0,255,0) if xx%500==0 else (0,140,0));d.text((xx+2,2),str(xx),fill=(255,255,0))
    for yy in range(0,Hf,100):d.line([(0,yy),(Wf,yy)],fill=(0,255,0) if yy%500==0 else (0,140,0));d.text((2,yy+2),str(yy),fill=(255,255,0))
    im.resize((Wf//2,Hf//2)).save(os.path.splitext(A.sortie)[0]+'_grille.jpg',quality=90);print('déroulée :',Wf,'x',Hf)

def texte_dans_boite(txt,police,boite,ech=4,graisse=0):
    """Dessine le texte en grand, le recadre au plus juste et le ramène exactement à la boîte mesurée (x0,y0,x1,y1) : masque 0..1."""
    x0,y0,x1,y1=boite;w,h=x1-x0+1,y1-y0+1;f=ImageFont.truetype(police,int(h*ech*1.4))
    l,t,r,b=f.getbbox(txt);im=Image.new('L',(r-l+40,b-t+40),0);ImageDraw.Draw(im).text((20-l,20-t),txt,font=f,fill=255)
    a=np.asarray(im);ys,xs=np.where(a>127);a=a[ys.min():ys.max()+1,xs.min():xs.max()+1]
    if graisse:  # < 0 : lettres plus fines (police moins grasse que l'original), > 0 : plus grasses
        k=max(1,int(round(abs(graisse)*a.shape[0]/h)));a=(cv2.erode if graisse<0 else cv2.dilate)(a,np.ones((k,k),np.uint8))
    return np.asarray(Image.fromarray(a).resize((w,h),Image.LANCZOS)).astype(np.float32)/255

def dessiner(A):
    S=json.load(open(A.plan));W,H=S['taille'];ech=4  # dessin 4 fois plus grand puis réduit : bords nets et sans escalier
    img=np.zeros((H,W,3),np.float32)+np.array(S['fond'],np.float32)
    def pose(masque,couleur,x0=0,y0=0,opacite=1.0):
        h,w=masque.shape;sl=img[y0:y0+h,x0:x0+w];a=masque[:sl.shape[0],:sl.shape[1],None]*opacite
        sl[:]=sl*(1-a)+np.array(couleur,np.float32)*a
    def forme(fn):
        big=Image.new('L',(W*ech,H*ech),0);fn(ImageDraw.Draw(big),ech)
        return np.asarray(big.resize((W,H),Image.LANCZOS)).astype(np.float32)/255
    for e in S['elements']:
        t=e['type'];c=e.get('couleur')
        if t=='anneaux':  # cercles décoratifs (tranches de betterave) : bandes plus sombres et liserés clairs, adoucis
            cx,cy=e['centre']
            for i,rr in enumerate(e['rayons']):
                ep=e.get('epaisseur',22)
                m=forme(lambda d,s:d.ellipse([(cx-rr)*s,(cy-rr)*s,(cx+rr)*s,(cy+rr)*s],outline=255,width=int(ep*s)))
                pose(cv2.GaussianBlur(m,(0,0),e.get('flou',2)),e['sombre'],opacite=e.get('opacite',0.35))
                m=forme(lambda d,s:d.ellipse([(cx-rr+ep)*s,(cy-rr+ep)*s,(cx+rr-ep)*s,(cy+rr-ep)*s],outline=255,width=int(5*s)))
                pose(cv2.GaussianBlur(m,(0,0),e.get('flou',2)),e['clair'],opacite=e.get('opacite',0.35)*0.6)
        elif t=='rect':
            x0,y0,x1,y1=e['boite'];r=e.get('rayon',0);coins=e.get('coins',[True]*4)
            pose(forme(lambda d,s:d.rounded_rectangle([x0*s,y0*s,x1*s,y1*s],radius=r*s,fill=255,corners=tuple(coins))),c)
        elif t=='cercle':
            cx,cy=e['centre'];r=e['rayon'];pose(forme(lambda d,s:d.ellipse([(cx-r)*s,(cy-r)*s,(cx+r)*s,(cy+r)*s],fill=255)),c)
        elif t=='texte':
            x0,y0,x1,y1=e['boite'];pose(texte_dans_boite(e['texte'],os.path.join(POLICES,e.get('police','Poppins-Bold.ttf')),e['boite'],graisse=e.get('graisse',0)),c,x0,y0)
        elif t=='icone':  # repris de l'image déroulée : pixels clairs (ou roses) de la boîte, contours lissés
            src=np.asarray(Image.open(e['source']).convert('RGB')).astype(np.float32);x0,y0,x1,y1=e['boite'];z=src[y0:y1+1,x0:x1+1]
            m=(z.min(2)>e.get('seuil',170)).astype(np.float32) if e.get('clair',True) else ((z[...,1]<0.45*z[...,0])&(z[...,0]>120)).astype(np.float32)
            if 'cercle' in e:  # ne garder que l'intérieur d'un rond (ex. feuille dans le badge)
                ccx,ccy,cr=e['cercle'];yy,xx=np.mgrid[y0:y1+1,x0:x1+1];m*=(np.hypot(xx-ccx,yy-ccy)<cr)
            n,lb,st,_=cv2.connectedComponentsWithStats(m.astype(np.uint8))  # points parasites retirés
            if n>2:m*=np.isin(lb,[k for k in range(1,n) if st[k,cv2.CC_STAT_AREA]>=0.03*st[1:,cv2.CC_STAT_AREA].max()])
            big=cv2.resize(m,None,fx=ech,fy=ech,interpolation=cv2.INTER_CUBIC);big=(cv2.GaussianBlur(big,(0,0),1.2*ech)>0.5).astype(np.float32)
            pose(cv2.resize(big,(m.shape[1],m.shape[0]),interpolation=cv2.INTER_AREA),c,x0,y0)
    Image.fromarray(np.clip(img,0,255).round().astype(np.uint8)).save(A.sortie);print('étiquette plate :',A.sortie,W,'x',H)

def enrouler(A):
    F=np.asarray(Image.open(A.plate).convert('RGB')).astype(np.float32);H,Wf=F.shape[:2]
    R=Wf/(2*np.radians(A.degres));W=int(round(2*R))  # vue de face : la largeur visible est le diamètre
    x=(np.arange(W)+0.5-R)/R;th=np.arcsin(np.clip(x,-1,1));u=Wf/2+th*R
    mx,my=np.meshgrid(u.astype(np.float32),np.arange(H,dtype=np.float32))
    out=cv2.remap(F,mx,my,cv2.INTER_CUBIC,borderMode=cv2.BORDER_REPLICATE)
    Image.fromarray(np.clip(out,0,255).round().astype(np.uint8)).save(A.enroulee);print('étiquette enroulée :',A.enroulee,W,'x',H,'-> --coins-photo 0,0,%d,%d'%(W,H))

p=argparse.ArgumentParser();sp=p.add_subparsers(dest='etape',required=True)
a=sp.add_parser('derouler');a.add_argument('photo');a.add_argument('sortie');a.add_argument('--corps',required=True);a.add_argument('--etiquette',required=True)
a.add_argument('--k',type=float,default=3);a.add_argument('--degres',type=float,default=88)
a=sp.add_parser('dessiner');a.add_argument('plan');a.add_argument('sortie')
a=sp.add_parser('enrouler');a.add_argument('plate');a.add_argument('enroulee');a.add_argument('--degres',type=float,default=88)
A=p.parse_args();{'derouler':derouler,'dessiner':dessiner,'enrouler':enrouler}[A.etape](A)
