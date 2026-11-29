"""Exemple (MYBEET → Betalia, 29/11/2026) : plan qui efface les informations du concurrent sur SON étiquette et écrit celles de l'élève
au même endroit, mêmes tailles, mêmes couleurs (prises sur l'étiquette du concurrent).
Usage : ~/.cache/sr/env/bin/python exemple_mybeet_vers_betalia.py <deroulee_concurrent.png> <deroulee_photo_eleve.png> <plan.json>
Mesures (image déroulée k=2 de l'image 14270, corps 145-900, étiquette 527-1555) : relevées avec la grille de « fabriquer_etiquette.py derouler »."""
import sys,os,json,numpy as np
from PIL import Image,ImageFont
src,photo,sortie=sys.argv[1:4]
POL=os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','polices','Poppins-Bold.ttf')
D=np.asarray(Image.open(src).convert('RGB')).astype(int);mn,mx=D.min(2),D.max(2)
def couleur(x0,y0,x1,y1,quoi):
    z=D[y0:y1,x0:x1].reshape(-1,3);m=z.min(1)
    sel=z[m>=max(150,np.percentile(m,90)-15)] if quoi=='clair' else z[(m<150)&(z.max(1)>z.min(1)+60)]
    return [int(v) for v in np.median(sel,0)]
blanc_txt=couleur(507,696,1742,863,'clair')          # blanc des lettres « EKSTRAKT »
rouge_pastille=couleur(786,1411,1484,1498,'fonce')    # texte de la pastille
rouge_panneau=couleur(632,1869,1022,1969,'fonce')     # texte « kapsulek »
rond=couleur(430,1860,570,1950,'fonce')               # rond du « 60 »
blanc_pastille=couleur(690,1380,780,1515,'clair')
def ligne(txt,xc,y0,y1,couleur_):  # hauteur imposée (de la boîte d'origine), largeur selon la police, centrée
    f=ImageFont.truetype(POL,400);l,t,r,b=f.getbbox(txt);w=int(round((r-l)/(b-t)*(y1-y0)))
    return {"type":"texte","texte":txt,"boite":[int(xc-w/2),y0,int(xc-w/2)+w,y1],"couleur":couleur_},w
el=[]
# logo : feuille Betalia (reprise de la photo de l'élève) + « Betalia », centrés comme « (sourire) MyBeet »
t,wt=ligne("Betalia",0,346,491+12,blanc_txt)  # hauteur du M de MyBeet (+ le « l » un peu plus haut)
wi=int(174*237/179);gap=40;tot=wi+gap+wt;x0=int((600+1637)/2-tot/2)
el.append({"type":"icone","source":photo,"boite":[668,294,904,472],"seuil":170,"vers":[x0,350,x0+wi,523],"couleur":blanc_txt})
t["boite"]=[x0+wi+gap,346,x0+wi+gap+wt,503];el.append(t)
el.append(ligne("EXTRAIT",1124,696,863,blanc_txt)[0])
el.append(ligne("DE BETTERAVE",1120,886,1058,blanc_txt)[0])
# « FER | VITAMINE C » à la hauteur de « ŻELAZO | WITAMINA C » (majuscules 1130-1206), barre fine
a,wa=ligne("FER",0,1130,1206,blanc_txt);b,wb=ligne("VITAMINE C",0,1130,1206,blanc_txt);g=40;tot=wa+g+10+g+wb;x=int(1117-tot/2)
a["boite"]=[x,1130,x+wa,1206];b["boite"]=[x+wa+2*g+10,1130,x+wa+2*g+10+wb,1206]
a["graisse"]=-3;b["graisse"]=-3
el+=[a,{"type":"rect","boite":[x+wa+g,1112,x+wa+g+7,1222],"rayon":3,"couleur":blanc_txt},b]
# pastille élargie (texte plus long) puis texte, même hauteur de lettres que « Suplement diety »
p,wp=ligne("Complément alimentaire",1134,1400,1500,rouge_pastille);pad=105
el.append({"type":"rect","boite":[1134-wp//2-pad,1363,1134+wp//2+pad,1530],"rayon":83,"couleur":blanc_pastille});el.append(p)
# panneau : « 60 » (rond d'origine gardé) + « gélules » à la place de « kapsulek » ; badge « 100 % végan » à la place des 2 icônes
el.append({"type":"cercle","centre":[503,1890],"rayon":99,"couleur":rond})  # rond du « 60 » redessiné (le sous-titre en cachait le haut)
el.append(ligne("60",503,1852,1928,blanc_txt)[0])
gl,wg=ligne("gélules",0,1862,1975,rouge_panneau);gl["boite"]=[640,1862,640+wg,1975];el.append(gl)
el.append({"type":"cercle","centre":[1470,1912],"rayon":175,"couleur":rond})
el.append({"type":"icone","source":photo,"boite":[1385,1550,1550,1712],"seuil":170,"cercle":[1467,1720,175],"vers":[1415,1770,1525,1876],"couleur":blanc_txt})
el.append(ligne("100%",1470,1888,1950,blanc_txt)[0]);el.append(ligne("végan",1470,1965,2035,blanc_txt)[0])
plan={"fond_image":src,"effacer":[
  {"boite":[585,335,1650,540],"quoi":"tout","remplir":"rose"},            # logo MyBeet (boîte entière : sinon l'ombre des lettres reste)
  {"boite":[495,685,1755,875],"quoi":"tout","remplir":"rose"},            # EKSTRAKT
  {"boite":[490,875,1750,1068],"quoi":"tout","remplir":"rose"},           # Z BURAKA
  {"boite":[550,1092,1685,1215],"quoi":"tout","remplir":"rose"},          # ŻELAZO | WITAMINA C
  {"boite":[775,1400,1495,1505],"quoi":"fonce","remplir":"blanc"},        # Suplement diety
  {"boite":[320,1660,1928,1850],"quoi":"tout","remplir":"blanc"},         # sous-titre polonais incrusté sur l'image de référence (sur le panneau ; bords fondus)
  {"boite":[1928,1660,2050,1850],"quoi":"tout","remplir":"rose"},         #   sa fin, sur le rose à droite du panneau (bord du panneau en x 1928)
  {"boite":[620,1858,1035,1980],"quoi":"fonce","remplir":"blanc"},        # kapsulek
  {"boite":[1135,1760,1830,2056],"quoi":"tout","remplir":"blanc"}],       # 2 icônes (feuille, drapeau)
 "elements":el}
json.dump(plan,open(sortie,'w'),ensure_ascii=False,indent=1);print('plan écrit :',sortie,'| couleurs :',blanc_txt,rouge_pastille,rouge_panneau,rond,blanc_pastille)
