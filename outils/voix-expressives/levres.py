"""Bouche qui continue de parler après la voix française (l'élève, 29/11/2026) : pour chaque réplique, compare la fin de la parole
d'origine (mots de analyse.json, transcription de la vidéo source) à la fin de la voix française posée (fiche.debut + alignement tts).
Usage : python3 levres.py travail/<REF> [--seuil 0.5]
Affiche les répliques où la bouche bouge encore plus de --seuil secondes après la voix, avec le texte d'origine.
Remèdes (MYBEET 1435027404874910) : écart < 1 s → ralentir la voix (atempo 0,89 au plus, même début de parole) ;
écart > 1 s → réécrire la phrase plus longue, plus proche de l'original (texte validé par l'élève), puis régénérer cette réplique seule.
Pièges vécus : Whisper « étire » parfois un mot sur 3 s (« Musisz ») ou le colle à la réplique d'avant ; ces mots sont ignorés, mais
toujours vérifier les mots d'origine affichés avant de rallonger une phrase (MYBEET : L18 rallongée pour rien, 85 caractères perdus).
Rallonger seulement si la voix finit nettement avant le DERNIER vrai mot d'origine ; après, relancer levres.py : la voix ne doit pas dépasser les lèvres non plus."""
import json,os,argparse
P=argparse.ArgumentParser();P.add_argument('d');P.add_argument('--seuil',type=float,default=0.5);A=P.parse_args()
an=json.load(open(os.path.join(A.d,'analyse.json')));M=an['mots'];f=json.load(open(os.path.join(A.d,'fiche.json')));L=f['lignes']
cle=[k for k in M[0] if k not in ('a','b')][0];al=lambda i:json.load(open(os.path.join(A.d,'tts',i+'.json')))
out=[]
for k,l in enumerate(L):
    a=al(l['id']);fr0=l['debut']+a['character_start_times_seconds'][0];fr1=l['debut']+a['character_end_times_seconds'][-1]
    nxt=L[k+1]['debut_src'] if k+1<len(L) else an.get('duree',1e9)
    ws=[w for w in M if w['a']>=l['debut_src']-0.2 and w['a']<min(l.get('fin_fenetre',nxt),nxt)-0.4]
    ws=[w for w in ws if w['b']-w['a']<1.2 and w['a']>=(ws[0]['a'] if ws else 0)]   # mot « étiré » par Whisper (ex. « Musisz » 49,4-52,6 s) : faux, ignoré
    while len(ws)>1 and ws[-1]['a']<ws[-2]['b']-0.05:ws.pop()   # mot qui chevauche le précédent : appartient à la réplique suivante
    if not ws:continue
    out.append((ws[-1]['b']-fr1,l['id'],l.get('perso',''),fr0,l['texte'],' '.join(str(w[cle]).strip() for w in ws),ws[-1]['b']-ws[0]['a'],fr1-fr0))
bad=[o for o in out if o[0]>A.seuil]
print(f"{len(out)} répliques ; bouche qui continue plus de {A.seuil} s après la voix : {len(bad)} (dont {sum(o[0]>1 for o in out)} de plus d'1 s)")
for o in sorted(bad,reverse=True):print(f"{o[0]:5.2f}s  {o[1]:5} {o[2][:8]:8} {o[3]:6.1f}s  {o[4][:50]!r}  origine {o[6]:.2f}s / français {o[7]:.2f}s | {o[5][:70]}")
