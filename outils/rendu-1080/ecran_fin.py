"""Écran de fin de pub (style choisi par l'élève le 29/11/2026) : photo du produit de l'élève avec zoom lent, offre en bandeau rose,
garantie en blanc, « Lien ci-dessous » en jaune + flèche rose. Écrit une petite vidéo 1080x1920 à recoller sur les dernières secondes
(fondu de 10 images depuis la vidéo ; arrêter avant les bulles de fin de la fiche).
Usage : python3 ecran_fin.py <photo_produit> <sortie.mp4> [--offre "2 ACHETÉS + 1 OFFERT"] [--garantie "GARANTIE 90 JOURS"] [--lien "Lien ci-dessous"] [--images 99]
Vérifier l'offre et la garantie sur la page produit de l'élève avant de les écrire."""
from PIL import Image,ImageDraw,ImageFont,ImageFilter
import numpy as np,subprocess,os,argparse
a=argparse.ArgumentParser();a.add_argument('photo');a.add_argument('sortie');a.add_argument('--offre',default='2 ACHETÉS + 1 OFFERT');a.add_argument('--garantie',default='GARANTIE 90 JOURS');a.add_argument('--lien',default='Lien ci-dessous');a.add_argument('--images',type=int,default=99);A=a.parse_args()
P=os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','polices','Poppins-Bold.ttf')
W,H,N=1080,1920,A.images
ph0=Image.open(A.photo).convert('RGB')
def fond_photo(z):
    s=W/ph0.width*z;ph=ph0.resize((int(ph0.width*s),int(ph0.height*s)),Image.LANCZOS)
    fond=ph0.resize((W*3//2,int(ph0.height*W/ph0.width*1.5)),Image.LANCZOS)
    fond=fond.crop(((fond.width-W)//2,0,(fond.width-W)//2+W,min(fond.height,H))).resize((W,H)).filter(ImageFilter.GaussianBlur(30))
    m=Image.new('L',ph.size,255);md=ImageDraw.Draw(m)
    for k in range(60):md.line([(0,k),(ph.width,k)],fill=int(255*k/60));md.line([(0,ph.height-1-k),(ph.width,ph.height-1-k)],fill=int(255*k/60))
    x=(W-ph.width)//2;y=390-int((ph.height-ph0.height*W/ph0.width)*0.55)
    fond.paste(ph,(x,y),m);return fond
def calque():
    c=Image.new('RGBA',(W,H),(0,0,0,0));d=ImageDraw.Draw(c)
    def serre(txt,t,coul,k):
        f=ImageFont.truetype(P,t);bb=f.getbbox(txt);im=Image.new('RGBA',(bb[2]+10,bb[3]+10),(0,0,0,0));ImageDraw.Draw(im).text((5,0),txt,font=f,fill=coul)
        return im.resize((int(im.width*k),im.height),Image.LANCZOS)
    def pil(cx,cy,txt,t,fd,coul,k=1.0,contour=None,px=46,py=22):
        im=serre(txt,t,coul,k);w,h=im.width+2*px,int(t*1.05)+2*py;x0,y0=cx-w//2,cy-h//2
        if contour:d.rounded_rectangle([x0-6,y0-6,x0+w+6,y0+h+6],radius=(h+12)//2,fill=contour)
        d.rounded_rectangle([x0,y0,x0+w,y0+h],radius=h//2,fill=fd);c.alpha_composite(im,(cx-im.width//2,cy-int(t*0.62)))
    pil(540,225,A.offre,96,(214,26,88),(255,255,255),0.80,(255,255,255))
    pil(540,355,A.garantie,62,(255,255,255),(20,20,20),0.92,px=40,py=14)
    pil(540,1735,A.lien,70,(255,214,0),(15,15,15),px=40,py=16)
    cx,top=540,1815;d.polygon([(cx-22,top),(cx+22,top),(cx+22,top+40),(cx+52,top+40),(cx,top+92),(cx-52,top+40),(cx-22,top+40)],fill=(226,40,120),outline=(255,255,255))
    return c
C=calque()
w=subprocess.Popen(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}','-r','30','-i','-','-c:v','libx264','-crf','10','-pix_fmt','yuv444p',A.sortie],stdin=subprocess.PIPE)
for k in range(N):
    im=fond_photo(1+0.04*k/(N-1)).convert('RGBA');im.alpha_composite(C);w.stdin.write(np.asarray(im.convert('RGB')).tobytes())
w.stdin.close();w.wait();print('écrit',A.sortie)
