"""Calage sur la bouche : compare, phrase par phrase, la durée de la voix française à celle de la parole d'origine (quand la bouche bouge),
et ralentit légèrement les phrases trop courtes (jamais d'accélération, règle de l'élève).
Usage : python3 calage_bouche.py travail/<REF> [--voixoff L50,L51] [--ralentir L03:0.88,L18:0.88]
- Sans --ralentir : tableau COURT / LONG / OK (rapport durée FR / durée d'origine, écart de fin). Une phrase COURTE (< 0,85) laisse la bouche
  bouger après la voix ; une phrase LONGUE (> 1,15) continue alors que la bouche s'est arrêtée. À corriger en priorité sur les personnes visibles.
  COURT : ralentir de 10-13 % (0,88-0,9) si ça suffit, sinon réécrire plus long ; LONG : réécrire plus court.
  Les mots très courts (« Toi ? », « Pas moi. ») ne peuvent pas être plus courts sans accélérer : les laisser.
- --ralentir : étire tts/<id>.mp3 (atempo, même voix, même hauteur) et ses temps de mots (tts/<id>.json) ; garde *.avant_ralenti ;
  vérifie que la phrase finit avant la suivante.
Parole d'origine : dm/htdemucs/full/vocals.wav (séparation). La mesure se trompe si l'intervalle contient d'autres voix (rires, cris) : vérifier les gros écarts à l'oreille.
Mesuré sur MB1470 (29/11/2026) : 25 phrases retouchées, 1 → 18 dans la bonne durée (±15 %)."""
import sys,os,json,argparse,subprocess,shutil,numpy as np
p=argparse.ArgumentParser();p.add_argument('d');p.add_argument('--voixoff',default='');p.add_argument('--ralentir',default='');A=p.parse_args();d=A.d
f=json.load(open(os.path.join(d,'fiche.json')));L=f['lignes'];ids=[l['id'] for l in L]
if A.ralentir:
    for x in A.ralentir.split(','):
        k,fa=x.split(':');fa=float(fa);mp3=os.path.join(d,'tts',k+'.mp3');js=os.path.join(d,'tts',k+'.json')
        if not os.path.exists(mp3+'.avant_ralenti'):shutil.copy(mp3,mp3+'.avant_ralenti');shutil.copy(js,js+'.avant_ralenti')
        subprocess.run(['ffmpeg','-v','error','-y','-i',mp3+'.avant_ralenti','-filter:a',f'atempo={fa}','-c:a','libmp3lame','-b:a','192k','-ar','44100',mp3],check=True)
        al=json.load(open(js+'.avant_ralenti'))
        for c in ('character_start_times_seconds','character_end_times_seconds'):al[c]=[round(t/fa,4) for t in al[c]]
        json.dump(al,open(js,'w'));i=ids.index(k);l=L[i];l['vitesse_post']=fa
        fin=l['debut']+al['character_end_times_seconds'][-1];suiv=L[i+1]['debut'] if i+1<len(L) else 1e9
        print(k,f'x{fa} : finit à {fin:.2f} s, suivante à {suiv:.2f} s','OK' if fin<suiv-0.1 else 'CHEVAUCHE : ralentir moins')
    json.dump(f,open(os.path.join(d,'fiche.json'),'w'),ensure_ascii=False,indent=1);sys.exit()
b=subprocess.run(['ffmpeg','-v','error','-i',os.path.join(d,'dm','htdemucs','full','vocals.wav'),'-ac','1','-ar','16000','-f','s16le','-'],capture_output=True).stdout
x=np.frombuffer(b,np.int16)/32768;h=160;n=len(x)//h;e=10*np.log10((x[:n*h].reshape(n,h)**2).mean(1)+1e-12)
vo=set(v for v in A.voixoff.split(',') if v)
print('état  id   perso durée_origine durée_FR rapport fin_FR-fin_origine texte')
for i,l in enumerate(L):
    al=json.load(open(os.path.join(d,'tts',l['id']+'.json')))
    fs=l['debut']+al['character_start_times_seconds'][0];fe=l['debut']+al['character_end_times_seconds'][-1]
    lo=l['debut']-0.4;hi=(L[i+1]['debut']-0.15) if i+1<len(L) else n/100
    seg=e[int(lo*100):int(hi*100)];idx=np.where(seg>max(-40,seg.max()-28))[0]
    if not len(idx):print('  ?  ',l['id'],'pas de parole d origine');continue
    do=(idx[-1]-idx[0])/100;df=fe-fs;r=df/max(do,0.05)
    etat='VOIX-OFF' if l['id'] in vo else ('OK' if 0.85<=r<=1.15 else ('COURT' if r<0.85 else 'LONG'))
    print(f"{etat:8} {l['id']} {l.get('perso','')}  {do:5.2f}s  {df:5.2f}s  {r:4.2f}  {fe-(lo+idx[-1]/100):+5.2f}  {l['texte'][:60]}")
