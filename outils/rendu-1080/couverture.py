"""Image de couverture d'une pub (miniature) : une image forte de la vidéo + un titre accrocheur (+ photo du produit en option).
Usage : python3 couverture.py <video.mp4> <sortie.jpg> --temps 31.0 --titre "MON FILS DE 11 ANS A APPELÉ L'AMBULANCE POUR MOI"
        [--sous-titre "Voici ce que j'ai changé ensuite"] [--photo produit/img1.png] [--couleur 216,27,96] [--recadre-4x5]
- Le titre est posé sur un cadre sombre arrondi dans le tiers bas (il cache aussi le bandeau des sous-titres de la vidéo) ;
- --photo : pastille ronde avec le flacon en bas à droite ; --recadre-4x5 : écrit aussi <sortie>_4x5.jpg (1080x1350, fil d'actualité).
Polices : outils/polices/Poppins-Bold.ttf."""
import sys,os,argparse,subprocess,numpy as np
from PIL import Image,ImageDraw,ImageFont,ImageFilter
p=argparse.ArgumentParser();p.add_argument('video');p.add_argument('sortie');p.add_argument('--temps',type=float,required=True);p.add_argument('--titre',required=True)
p.add_argument('--sous-titre',default='');p.add_argument('--photo');p.add_argument('--couleur',default='216,27,96');p.add_argument('--recadre-4x5',action='store_true')
p.add_argument('--photo-centre',default='0.5,0.5',help='centre du flacon dans la photo (fractions), ex. 0.29,0.5');p.add_argument('--photo-taille',type=float,default=1.0,help='côté du carré gardé (fraction de la photo)');A=p.parse_args()
FONT=os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','polices','Poppins-Bold.ttf');C=tuple(int(x) for x in A.couleur.split(','))
raw=subprocess.run(['ffmpeg','-v','error','-ss',str(A.temps),'-i',A.video,'-frames:v','1','-f','image2pipe','-vcodec','png','-'],capture_output=True).stdout
import io;im=Image.open(io.BytesIO(raw)).convert('RGB');W,H=im.size;k=W/1080
def couper(txt,f,lmax):
    ws=txt.split();L=[];cur=''
    for w in ws:
        t=(cur+' '+w).strip()
        if f.getlength(t)<=lmax:cur=t
        else:L.append(cur);cur=w
    return L+[cur]
taille=int(84*k)
while True:
    f=ImageFont.truetype(FONT,taille);L=couper(A.titre,f,W*0.84)
    if len(L)<=4 or taille<40*k:break
    taille-=4
fs=ImageFont.truetype(FONT,int(taille*0.5));lh=int(taille*1.12);hs=int(taille*0.75) if A.sous_titre else 0
bh=len(L)*lh+hs+int(70*k);yc=int(H*0.73);y0=yc-bh//2;y1=y0+bh
calque=Image.new('RGBA',(W,H),(0,0,0,0));d=ImageDraw.Draw(calque)
d.rounded_rectangle([int(W*0.025),y0,int(W*0.975),y1],radius=int(36*k),fill=(15,15,20,255))  # opaque : sinon le bandeau des sous-titres de la vidéo se voit à travers
d.rounded_rectangle([int(W*0.025),y0,int(W*0.025)+int(14*k),y1],radius=int(7*k),fill=C+(255,))
y=y0+int(35*k)+lh//2
for l in L:d.text((W//2,y),l,font=f,fill=(255,255,255),anchor='mm');y+=lh
if A.sous_titre:d.text((W//2,y-lh//2+hs//2+int(8*k)),A.sous_titre,font=fs,fill=C+(255,),anchor='mm')
im=Image.alpha_composite(im.convert('RGBA'),calque)
if A.photo:
    ph=Image.open(A.photo).convert('RGB');s=int(330*k);c=int(min(ph.size)*A.photo_taille);cx,cy=(float(v) for v in A.photo_centre.split(','));x0=int(min(max(cx*ph.width-c/2,0),ph.width-c));y0p=int(min(max(cy*ph.height-c/2,0),ph.height-c));ph=ph.crop((x0,y0p,x0+c,y0p+c)).resize((s,s),Image.LANCZOS)
    m=Image.new('L',(s,s),0);ImageDraw.Draw(m).ellipse([0,0,s-1,s-1],fill=255);bord=Image.new('RGBA',(s+int(16*k),)*2,(0,0,0,0));ImageDraw.Draw(bord).ellipse([0,0,bord.width-1,bord.height-1],fill=(255,255,255,255))
    px,py=W-s-int(60*k),y0-s-int(40*k);im.alpha_composite(bord,(px-int(8*k),py-int(8*k)));im.paste(ph,(px,py),m)
im=im.convert('RGB');im.save(A.sortie,quality=92);print('écrit :',A.sortie,im.size)
if A.recadre_4x5:
    h4=int(W*5/4);top=min(max(0,y1+int(30*k)-h4),H-h4);im.crop((0,top,W,top+h4)).save(A.sortie.rsplit('.',1)[0]+'_4x5.jpg',quality=92);print('écrit aussi la version 4x5 (1080x1350)')
