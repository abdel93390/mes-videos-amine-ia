"""Version courte d'une pub traduite : garde des groupes de phrases de la voix, coupés exactement entre deux phrases.
Usage : python3 version_courte.py <dossier> <video_finie.mp4> <sortie.mp4> --phrases "L001-L003,L057,L066-L067,L080-L082,L098-L099:407.03,L112-L121"
- « Lx-Ly » : phrases de Lx à Ly (dans l'ordre de fiche.lignes) ; « :T » force le début du morceau à T secondes (ex. pour garder un écran titre juste avant).
- Début d'un morceau : quand la voix commence la 1re phrase (alignement tts/<id>.json) ; fin : 0,35 s après la dernière phrase,
  sans jamais déborder sur la phrase suivante ; si la dernière phrase est la dernière de la vidéo, jusqu'à la fin de la vidéo (carte de fin, badges).
- --decalage S : la vidéo finie a été coupée de S secondes au début (ex. 3.9333 pour 118 images) ; les « :T » restent en temps de la fiche.
- Coupes franches à l'image, son en fondu de 30 ms à chaque coupe ; une seule compression (crf 20), morceau par morceau (peu de mémoire). Écrit aussi <sortie>.json (morceaux gardés)."""
import sys,os,json,argparse,subprocess
p=argparse.ArgumentParser();p.add_argument('d');p.add_argument('video');p.add_argument('sortie');p.add_argument('--phrases',required=True);p.add_argument('--decalage',type=float,default=0,help="secondes coupées au début de la vidéo finie (moments de la fiche moins ce décalage)");A=p.parse_args()
f=json.load(open(os.path.join(A.d,'fiche.json')));L=f['lignes'];pos={l['id']:i for i,l in enumerate(L)}
dur=float(subprocess.run(['ffprobe','-v','error','-show_entries','format=duration','-of','csv=p=0',A.video],capture_output=True,text=True).stdout)
def al(i):return json.load(open(os.path.join(A.d,'tts',L[i]['id']+'.json')))
morceaux=[]
for g in A.phrases.split(','):
    g,_,force=g.partition(':');a,_,b=g.partition('-');b=b or a;ia,ib=pos[a],pos[b]
    s=L[ia]['debut']+al(ia)['character_start_times_seconds'][0] if not force else float(force)
    e=L[ib]['debut']+al(ib)['character_end_times_seconds'][-1]+0.35
    if ib+1<len(L):e=min(e,L[ib+1]['debut']-0.05)-A.decalage
    else:e=dur
    s-=A.decalage
    morceaux.append((round(s,3),round(e,3),[L[i]['id'] for i in range(ia,ib+1)]))
import tempfile
tmp=tempfile.mkdtemp(prefix='courte_');liste=os.path.join(tmp,'liste.txt')
with open(liste,'w') as fl:
    for k,(s_,e_,_) in enumerate(morceaux):  # un morceau à la fois (couper tout d'un coup avec trim gardait toute la vidéo en mémoire : tué en 1080)
        d=e_-s_;m=os.path.join(tmp,f'm{k:02d}.mp4')
        subprocess.run(['ffmpeg','-v','error','-y','-ss',f'{s_:.3f}','-i',A.video,'-t',f'{d:.3f}','-af',f'afade=t=in:d=0.03,afade=t=out:st={max(0,d-0.03):.3f}:d=0.03',
                        '-c:v','libx264','-crf','20','-preset','medium','-pix_fmt','yuv420p','-c:a','aac','-b:a','160k','-ar','44100',m],check=True)
        fl.write(f"file '{m}'\n")
subprocess.run(['ffmpeg','-v','error','-y','-f','concat','-safe','0','-i',liste,'-c','copy','-movflags','+faststart',A.sortie],check=True)
tot=sum(e-s for s,e,_ in morceaux)
json.dump([{'debut':s,'fin':e,'phrases':ids} for s,e,ids in morceaux],open(A.sortie+'.json','w'),ensure_ascii=False,indent=1)
for s,e,ids in morceaux:print(f"{s:7.2f}-{e:7.2f} ({e-s:4.1f} s) {ids[0]}…{ids[-1]} : "+' '.join(L[pos[i]]['texte'] for i in ids)[:110])
print(f"version courte : {tot:.1f} s -> {A.sortie}")
