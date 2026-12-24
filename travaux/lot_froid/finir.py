#!/usr/bin/env python3
"""finir.py <dossier> [base.mp4] [--sortie f.mp4] : voix en cache (<dossier>/voix) posée aux moments d'origine,
sous-titres FR, fond facultatif (SANS_FOND=1 : voix seule). Sortie 1080x1920, son avant mise à -14 LUFS.
Réglages (variables) : AVANCE, GAP, TMAX, MINST, DUREE, SUB_Y. Voir LISEZMOI.md."""
import json, os, re, subprocess, sys, tempfile, numpy as np
from PIL import Image, ImageDraw, ImageFont
V=os.path.abspath(sys.argv[1])+'/'
args=sys.argv[2:]
base=V+'src.mp4'; sortie=V+'brut.mp4'; sub_y=int(os.environ.get('SUB_Y',1500)); fmt=os.environ.get('FORMAT','')
i=0
while i<len(args):
    if args[i]=='--sortie': sortie=args[i+1]; i+=2
    else: base=args[i]; i+=1
SR=44100
def pcm(f,ss=None):
    c=['ffmpeg','-v','error','-i',f,'-vn','-ac','1','-ar',str(SR),'-f','f32le','-']
    return np.frombuffer(subprocess.run(c,capture_output=True,check=True).stdout,np.float32).copy()
def dur(f): return float(subprocess.run(['ffprobe','-v','error','-show_entries','format=duration','-of','csv=p=0',f],capture_output=True,text=True).stdout)
D=float(os.environ.get('DUREE') or dur(V+'src.mp4'))
lig=json.load(open(V+'voix/lignes.json'))
TMAX=float(os.environ.get('TMAX',1.15))
# --- voix : coupe les silences de bord, accélère un peu si ça dépasse, pousse la suite si besoin
cl=[];prev_end=-0.1;rapport=[]
for j,l in enumerate(lig):
    f=V+f'voix/{l["id"]}.mp3'
    w=subprocess.run(['ffmpeg','-v','error','-i',f,'-af','silenceremove=start_periods=1:start_threshold=-45dB:start_silence=0.03,areverse,silenceremove=start_periods=1:start_threshold=-45dB:start_silence=0.03,areverse','-ac','1','-ar',str(SR),'-f','f32le','-'],capture_output=True,check=True).stdout
    w=np.frombuffer(w,np.float32).copy(); d=len(w)/SR
    nxt=lig[j+1]['debut'] if j+1<len(lig) else D
    slot=nxt-l['debut']
    t=min(TMAX,max(1.0,d/max(slot-0.08,0.3)))
    if t>1.001:
        w=np.frombuffer(subprocess.run(['ffmpeg','-v','error','-f','f32le','-ar',str(SR),'-ac','1','-i','-','-af',f'atempo={t:.3f}','-f','f32le','-'],input=w.tobytes(),capture_output=True,check=True).stdout,np.float32).copy()
    st=max(float(os.environ.get('MINST',0)),l['debut']-float(os.environ.get('AVANCE',0.25)),prev_end+float(os.environ.get('GAP',0.06))); en=st+len(w)/SR; prev_end=en
    cl.append((l,w,st,en,t))
    rapport.append(f'{l["id"]}: cible {l["debut"]:.2f} -> posé {st:.2f}-{en:.2f} (voix {d:.2f}s, tempo x{t:.2f}, retard {st-l["debut"]:+.2f})')
print('\n'.join(rapport)); print(f'fin de la dernière phrase {prev_end:.2f}s pour une vidéo de {D:.2f}s')
if prev_end>D-0.05: print('!! la voix dépasse la vidéo')
voix=np.zeros(int(D*SR)+SR,np.float32)
for l,w,st,en,t in cl:
    a=int(st*SR); e=min(a+len(w),len(voix)); voix[a:e]+=w[:e-a]
# niveaux : voix ~ -17 dBFS RMS en parole, fond baissé pour rester 9 dB sous la voix au plus
fondf=V+'dm/htdemucs/full/no_vocals.wav'
fond=np.zeros(len(voix),np.float32) if os.environ.get('SANS_FOND') else pcm(fondf); fond=np.pad(fond,(0,max(0,len(voix)-len(fond))))[:len(voix)]
act=np.abs(voix)>0.01
rv=np.sqrt(np.mean(voix[act]**2)); voix*=10**(-17/20)/rv
rf=np.sqrt(np.mean(fond**2))+1e-9
g=min(1.0,10**((-17-9)/20)/rf) if rf>0 else 1.0
fond*=g
if os.environ.get('SANS_FOND'): fond*=0.0   # l'élève 21/12 : aucune musique, voix seule
mix=voix+fond
mix[:int(D*SR)]
pk=np.abs(mix).max()
if pk>0.95: mix*=0.95/pk
print(f'fond RMS {20*np.log10(rf):.1f} dB -> gain {20*np.log10(g):.1f} dB ; pic {pk:.2f}')
tmp=tempfile.mkdtemp(prefix='finir_'); wav=tmp+'/mix.wav'
open(tmp+'/mix.raw','wb').write(mix[:int(D*SR)].tobytes())
subprocess.run(['ffmpeg','-v','error','-y','-f','f32le','-ar',str(SR),'-ac','1','-i',tmp+'/mix.raw','-af','acompressor=threshold=-20dB:ratio=3:attack=5:release=100:makeup=2','-c:a','pcm_s16le',wav],check=True)
# silences > 1,5 s
sd=subprocess.run(['ffmpeg','-nostats','-i',wav,'-af','silencedetect=n=-40dB:d=1.5','-f','null','-'],capture_output=True,text=True).stderr
print('silences > 1,5 s :', re.findall(r'silence_(?:start|duration): [\d.]+',sd) or 'aucun')
json.dump([{'id':l['id'],'debut':round(st,2),'fin':round(en,2)} for l,w,st,en,t in cl],open(V+'voix/calage.json','w'))
# --- sous-titres : 2 à 4 mots, 1 ligne, fond semi-transparent juste à la taille du texte
FB='/home/user/mes-videos-amine-ia/outils/polices/Poppins-Bold.ttf'
font=ImageFont.truetype(FB,58)
def morceaux(txt):
    mots=txt.replace('’',"'").split(); out=[];cur=[]
    for m in mots:
        cur.append(m)
        fin=re.search(r'[,;:.!?]$',m)
        if len(cur)>=4 or (fin and len(cur)>=2): out.append(cur);cur=[]
    if cur:
        if out and len(cur)==1: out[-1]+=cur
        else: out.append(cur)
    res=[]
    for c in out:
        if font.getbbox(' '.join(c))[2]>860 and len(c)>2: h=(len(c)+1)//2; res+=[c[:h],c[h:]]
        else: res.append(c)
    return [re.sub(r'[,.;:]$','',' '.join(c)) for c in res]
subs=[]
for l,w,st,en,t in cl:
    ms=morceaux(l['texte']); poids=[len(m)+2 for m in ms]; tot=sum(poids); a=st
    for m,p in zip(ms,poids):
        e=a+(en-st)*p/tot; subs.append((m,a,e)); a=e
for k in range(len(subs)-1): subs[k]=(subs[k][0],subs[k][1],subs[k+1][1]) if subs[k+1][1]-subs[k][2]<0.4 else subs[k]
png=[]
for k,(m,a,e) in enumerate(subs):
    tw=font.getbbox(m); w=tw[2]-tw[0]+56; h=96
    im=Image.new('RGBA',(w,h),(0,0,0,0)); d=ImageDraw.Draw(im)
    d.rounded_rectangle([0,0,w-1,h-1],radius=26,fill=(0,0,0,110))
    d.text((28-tw[0],h//2),m,font=font,fill=(255,255,255,255),anchor='lm')
    p=f'{tmp}/s{k}.png'; im.save(p); png.append((p,w,h,a,e))
json.dump([{'texte':m,'a':round(a,2),'e':round(e,2)} for m,a,e in subs],open(V+'voix/soustitres.json','w'),ensure_ascii=False,indent=1)
# --- rendu
fc=f'[0:v]scale=1080:1920:flags=lanczos,unsharp=5:5:0.5:3:3:0.0[v0];'
cmd=['ffmpeg','-v','error','-y','-i',base,'-i',wav]
last='v0'
_F=float(os.environ.get("SUB_FIN",1e9)); png=[(p,w,h,a,min(e,_F)) for p,w,h,a,e in png if a<_F]
for k,(p,w,h,a,e) in enumerate(png):
    cmd+=['-i',p]
    fc+=f'[{last}][{k+2}:v]overlay=x=(W-w)/2:y={sub_y}-h/2:enable=\'between(t,{a:.2f},{e:.2f})\'[v{k+1}];'; last=f'v{k+1}'
fc=fc.rstrip(';')
cmd+=['-filter_complex',fc,'-map','['+last+']','-map','1:a','-t',f'{D:.3f}','-c:v','libx264','-crf','17','-preset','medium','-pix_fmt','yuv420p','-c:a','aac','-b:a','192k','-movflags','+faststart',sortie]
subprocess.run(cmd,check=True); print('brut :',sortie)
