"""Réécoute chaque réplique générée SANS imposer la langue : trouve les phrases que la voix prononce avec un accent étranger
(l'élève : « à un moment, tu parles anglais »). controle.py impose le français et Whisper « corrige » alors l'accent : il ne le voit pas.
Usage : python3 ecoute_langue.py travail/<REF> [--dossier tts] [--seuil 0.6]
Pour chaque ligne de la fiche : langue détectée, texte entendu, ressemblance avec le texte voulu. Signale (<--) langue non française
ou ressemblance sous le seuil. Gratuit (Groq), environ 3 s par réplique (limite de 20 appels par minute).
Les chiffres (« 1100 mg ») et les homophones (« chauffée »/« chauffer ») ne sont pas des erreurs ; « No. » pour « Non. »,
« This man » pour « Des semaines », « L'île-dessus » pour « Lien en dessous » en sont (MYBEET 1435027404874910, voix eleven_v4).
Remède gratuit d'abord : une autre prise de la même voix déjà payée (ancien dossier tts_v2, tts_brut…), réécoutée de la même façon."""
import json,os,sys,time,difflib,re,argparse
sys.path.insert(0,'/home/user/amine-monteur-video-ia/amine/scripts')
from analyse import transcrire_groq
P=argparse.ArgumentParser();P.add_argument('d');P.add_argument('--dossier',default='tts');P.add_argument('--seuil',type=float,default=0.6);A=P.parse_args()
f=json.load(open(os.path.join(A.d,'fiche.json')));cle=os.environ.get('GROQ_API_KEY','cloud');out=[]
norm=lambda s:re.sub(r"[^a-zàâçéèêëîïôûùüœ0-9 ]"," ",s.lower()).split()
for l in f['lignes']:
    for essai in range(4):
        try:r=transcrire_groq(os.path.join(A.d,A.dossier,l['id']+'.mp3'),None,cle);break
        except Exception as e:print('attente',l['id'],str(e)[:80],flush=True);time.sleep(20)
    sim=difflib.SequenceMatcher(None,norm(l['texte']),norm(r['text'])).ratio()
    out.append({'id':l['id'],'debut':l['debut'],'perso':l.get('perso'),'langue':r['language'],'texte':l['texte'],'entendu':r['text'].strip(),'sim':round(sim,2)})
    flag='  <--' if (r['language']!=f.get('langue_cible','fr') or sim<A.seuil) else ''
    print(f"{l['id']:5} {l['debut']:6.1f} {r['language']:3} {sim:.2f} | {l['texte'][:45]} | {r['text'].strip()[:60]}{flag}",flush=True)
    time.sleep(3.2)
json.dump(out,open(os.path.join(A.d,'ecoute_langue.json'),'w'),ensure_ascii=False,indent=1)
print('écrit :',os.path.join(A.d,'ecoute_langue.json'))
