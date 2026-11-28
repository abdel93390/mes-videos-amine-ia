"""Sous-titres karaoké SANS bandeau : texte blanc à contour posé sur l'image (vidéo passée à l'effaceur),
le mot en train d'être dit s'écrit en couleur (rose Betalia 216,27,96 par défaut).
Pour le style bandeau blanc, c'est `outils/bandeau-blanc/bandeau.py --karaoke` qu'il faut utiliser.

Usage : python3 karaoke.py travail/<REF> [--couleur 216,27,96] [--plans_autre 4973-5038,6829-7347 --autre_couleur 255,212,0] [--annuler]
- --plans_autre : plans dont le fond a déjà la couleur du karaoké (photos produit sur fond rose) : le mot dit y prend --autre_couleur (jaune par défaut).
- Reprend EXACTEMENT les sous-titres de rendu.py (fiche.rendu.sous_titres, mode « mots » ou « phrase », voix finale tts/<id>.json) :
  mêmes coupures, mêmes moments, même police, même taille, même contour.
- Écrit chaque sous-titre en morceaux (avant / mot dit / après) dans fiche.rendu.textes (marqués "karaoke": true, remplacés à chaque lancement ;
  les autres textes, ex. une accroche, sont gardés), et range le style dans fiche.rendu.sous_titres_karaoke : rendu.py ne dessine plus les sous-titres blancs.
- Écrit cues_final.json : après le rendu, `cp travail/<REF>/cues_final.json travail/<REF>/cues.json` puis controle.py.
- --annuler : remet les sous-titres blancs d'origine.
Rendu : TOUJOURS avec outils/rendu-1080/rendu_memoire.py (des centaines de textes : rendu.py seul manque de mémoire)."""
import sys,os,json,argparse
sys.path.insert(0,'/home/user/amine-monteur-video-ia/amine/scripts')
import rendu
from common import police
p=argparse.ArgumentParser();p.add_argument('d');p.add_argument('--couleur',default='216,27,96');p.add_argument('--annuler',action='store_true')
p.add_argument('--autre_couleur',default='255,212,0',help="couleur du mot dit sur les plans --plans_autre (fond de la couleur de la marque)")
p.add_argument('--plans_autre',default='',help="images a-b,c-d où le fond a la couleur du karaoké (ex. photos produit sur fond rose)");A=p.parse_args();d=A.d
fp=os.path.join(d,'fiche.json');f=json.load(open(fp,encoding='utf-8'));an=json.load(open(os.path.join(d,'analyse.json')))
fps,N,W,H=an['fps'],an['images'],an['largeur'],an['hauteur'];R=f.setdefault('rendu',{})
st=R.get('sous_titres') or R.get('sous_titres_karaoke')
if not st:raise SystemExit("pas de style de sous-titres dans fiche.rendu.sous_titres")
R['textes']=[t for t in R.get('textes',[]) if not t.get('karaoke')]
if A.annuler:
    R['sous_titres']=st;R.pop('sous_titres_karaoke',None);json.dump(f,open(fp,'w'),ensure_ascii=False,indent=1);print('sous-titres blancs remis');sys.exit()
KA=[int(x) for x in A.couleur.split(',')];KB=[int(x) for x in A.autre_couleur.split(',')]
AUTRE=[tuple(map(int,r.split('-'))) for r in A.plans_autre.split(',') if r]
coul_mot=lambda o:KB if any(a<=o<=b for a,b in AUTRE) else KA
cues=rendu.fabrique_cues(d,f,st,fps,N)
# mots de la voix finale, dans l'ordre (comme rendu.fabrique_cues)
ex=set(st.get('ids_exclus',[]));mots=[]
for l in f['lignes']:
    if l['id'] in ex:continue
    al=json.load(open(os.path.join(d,'tts',l['id']+'.json')))
    for w in rendu.mots_de(al):mots.append((w[0],l['debut']+w[1]))
maj=st.get('majuscules');taille0=st.get('taille',36);gr=st.get('graisse',700);nom=st.get('police');larg=st.get('largeur',600)
inter=st.get('interligne',1.28);y=st.get('y',int(H*0.8));cx=W/2
base={k:st[k] for k in ('couleur_ombre','decalage','flou','trait') if k in st};base.update(graisse=gr,police=nom,karaoke=True)
blanc=list(st.get('couleur',[255,255,255]))
k=0;textes=[];ecarts=0
for a,b,t in cues:
    # mots de ce sous-titre (un « mot » peut porter sa ponctuation isolée : « cœur ? »)
    n=len(t.split());pris=[];c=0
    while c<n and k<len(mots):pris.append(mots[k]);c+=len(mots[k][0].split());k+=1
    if ' '.join(m[0] for m in pris)!=t:ecarts+=1
    tt=t.upper() if maj else t
    lignes=rendu.coupe(tt,st.get('max_car_ligne',30))
    F,taille=rendu.ajuste(max(lignes,key=len),larg,taille0,gr,nom=nom)  # même taille que rendu.py
    lh=int(taille*inter);y0=y-lh*(len(lignes)-1)/2;esp=F.getlength(' ')
    # position (ligne, rang) de chaque mot de la voix dans les lignes affichées
    pos=[];
    for li,ln in enumerate(lignes):pos+=[(li,wi) for wi in range(len(ln.split()))]
    debuts=[];q=0
    for m in pris:
        debuts.append((max(a,round(m[1]*fps)),q));q+=len(m[0].split())
    for i,(s,q) in enumerate(debuts):
        e=(debuts[i+1][0]-1) if i+1<len(debuts) else b-1
        if e<s or q>=len(pos):continue
        nb=len(pris[i][0].split());li,wi=pos[q];vus={}
        def ajoute(txt,x,yy,coul):
            # rendu.py met en cache par (début, texte) : un même texte à deux places dans la même tranche prend une espace de plus
            v=vus.get(txt,0);vus[txt]=v+1;txt2=txt+' '*v
            textes.append({**base,"images":[s,e],"lignes":[txt2],"x":round(x+esp*v/2,1),"y":round(yy,1),"taille":taille,"couleur":coul,"largeur":10**5,"interligne":1.0})
        for lj,ln in enumerate(lignes):
            yy=y0+lj*lh
            if lj!=li:ajoute(ln,cx,yy,blanc);continue
            ws=ln.split();x0=cx-F.getlength(ln)/2
            av=' '.join(ws[:wi]);mo=' '.join(ws[wi:wi+nb]);ap=' '.join(ws[wi+nb:])
            xm=x0+(F.getlength(av+' ') if av else 0);xa=xm+F.getlength(mo+' ')
            if av:ajoute(av,x0+F.getlength(av)/2,yy,blanc)
            ajoute(mo,xm+F.getlength(mo)/2,yy,coul_mot(s))
            if ap:ajoute(ap,xa+F.getlength(ap)/2,yy,blanc)
R['textes']+=textes;R['sous_titres_karaoke']=st;R.pop('sous_titres',None)
json.dump(f,open(fp,'w'),ensure_ascii=False,indent=1)
json.dump(cues,open(os.path.join(d,'cues_final.json'),'w'),ensure_ascii=False)
print(f"{len(cues)} sous-titres, {len(textes)} morceaux de texte karaoké (couleur {KA}) ; sous-titres dont le texte ne colle pas aux mots de la voix : {ecarts}")
