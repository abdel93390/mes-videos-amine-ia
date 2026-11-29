"""Couverture « produit + offre » à partir d'une photo du produit DE L'ÉLÈVE (ex. image faite avec ChatGPT à partir de sa photo,
vérifiée : sa marque, ses vrais badges, pas de texte inventé, flacon entier).
Usage : python3 couverture_produit.py photo.jpg sortie.jpg [--format 9x16|4x5] [--offre "2 ACHETÉS + 1 OFFERT"] [--garantie "GARANTIE 90 JOURS"]
Pastilles comme l'écran de fin (textes-ecran/ecran_fin_pastilles.py) ; photo posée sur son propre fond flou, bords fondus ;
en 9x16, « Lien ci-dessous » + flèche en bas. Vérifier l'offre et la garantie sur la page produit."""
import sys,os,argparse,numpy as np
from PIL import Image,ImageFilter,ImageFont,ImageEnhance
sys.path.insert(0,os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','textes-ecran'));import ecran_fin_pastilles as FO
P=argparse.ArgumentParser();P.add_argument('photo');P.add_argument('sortie');P.add_argument('--format',default='9x16')
P.add_argument('--offre',default='2 ACHETÉS + 1 OFFERT');P.add_argument('--garantie',default='GARANTIE 90 JOURS');A=P.parse_args()
IN=FO.IN;ph=Image.open(A.photo).convert('RGB')
W,H,haut,yi,fl=(1080,1920,1425,250,True) if A.format=='9x16' else (1080,1350,1120,240,False)
fond=ph.resize((int(ph.width*H/ph.height*1.25),int(H*1.25)),Image.LANCZOS).filter(ImageFilter.GaussianBlur(28))
fond=ImageEnhance.Brightness(fond).enhance(0.62);x=(fond.width-W)//2;y=(fond.height-H)//2;can=fond.crop((x,y,x+W,y+H)).convert('RGBA')
im=ph.resize((int(ph.width*haut/ph.height),haut),Image.LANCZOS)
if im.width>W:im=im.crop(((im.width-W)//2,0,(im.width-W)//2+W,im.height))
m=np.ones((im.height,im.width),np.float32);f=60;r=np.linspace(0,1,f);m[:f]*=r[:,None];m[-f:]*=r[::-1][:,None]
if im.width<W:m[:,:f]*=r[None,:];m[:,-f:]*=r[::-1][None,:]
im=im.convert('RGBA');im.putalpha(Image.fromarray((m*255).astype(np.uint8)));can.alpha_composite(im,((W-im.width)//2,yi))
can.alpha_composite(FO.pastille(W,H,W/2,int(H*0.058),A.offre,ImageFont.truetype(IN+'Inter-Black.otf',84),(255,255,255),(214,26,92),128,contour=(4,(255,255,255)),serre=0.86,marge=46,largeur_max=W-40))
can.alpha_composite(FO.pastille(W,H,W/2,int(H*0.058)+112,A.garantie,ImageFont.truetype(IN+'Inter-ExtraBold.otf',58),(15,15,15),(255,255,255),90,serre=0.95,marge=44))
if fl:
    can.alpha_composite(FO.pastille(W,H,W/2,H-190,'Lien ci-dessous',ImageFont.truetype(IN+'Inter-ExtraBold.otf',62),(15,15,15),(255,214,0),100,serre=0.95,marge=46))
    can.alpha_composite(FO.fleche(W,H,W/2,H-80,100,(214,26,92)))
can.convert('RGB').save(A.sortie,quality=92);print('écrit',A.sortie,can.size)
