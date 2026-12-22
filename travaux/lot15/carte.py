import sys, numpy as np, cv2
sys.path.insert(0,'/tmp/claude-0/s/207627840059/scratchpad/main/outils/effacer-objets')
from effacer_objets import Lama
from PIL import Image, ImageDraw, ImageFont
img=cv2.cvtColor(cv2.imread('01/carte.png'),cv2.COLOR_BGR2RGB)
m=np.zeros(img.shape[:2],bool)
m[92:272,120:610]=True; m[290:422,90:635]=True; m[1102:1148,135:590]=True
out=Lama('/root/.cache/effaceur/big-lama.pt')(img,m)
im=Image.fromarray(out); d=ImageDraw.Draw(im)
P='/home/user/mes-videos-amine-ia/outils/polices/Poppins-Bold.ttf'
F=ImageFont.truetype(P,58); G=ImageFont.truetype(P,42)
for i,t in enumerate(["Le cadeau qu'on porte","tout l'hiver."]):
    d.text((360,150+i*78),t,font=F,fill=(240,205,130),anchor='mm')
d.rounded_rectangle([120,305,600,385],radius=40,fill=(226,184,100))
d.text((360,345),"LIVRAISON OFFERTE",font=G,fill=(70,10,25),anchor='mm')
im.save('01/carte_fr.png')
