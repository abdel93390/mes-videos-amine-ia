"""Fond musical libre de droits, composé ici (aucune musique d'autrui, donc aucun risque de réclamation sur Meta), et mixé très bas sous la voix.
Usage : python3 musique_fond.py <entree.mp4> <sortie.mp4> [--niveau -24] [--ambiance douce|espoir]
- Nappe lente (accords la-mineur / fa / do / sol, 8 s chacun), notes de piano légères, réverbération ; fondu au début et à la fin.
- Mixage : la musique baisse encore quand la voix parle (compression déclenchée par la voix). Vidéo copiée sans recompression."""
import sys,os,argparse,subprocess,tempfile,wave,numpy as np
p=argparse.ArgumentParser();p.add_argument('entree');p.add_argument('sortie');p.add_argument('--niveau',type=float,default=-24);p.add_argument('--ambiance',default='douce');A=p.parse_args()
dur=float(subprocess.run(['ffprobe','-v','error','-show_entries','format=duration','-of','csv=p=0',A.entree],capture_output=True,text=True).stdout)
SR=44100;n=int(dur*SR)+SR;t=np.arange(n)/SR;out=np.zeros((n,2))
f=lambda m:440*2**((m-69)/12)
PROG={'douce':[[57,60,64,69],[53,57,60,65],[48,55,60,64],[55,59,62,67]],'espoir':[[48,55,60,64],[55,59,62,67],[57,60,64,69],[53,57,60,65]]}[A.ambiance]
L=8.0;rng=np.random.default_rng(3)
for k in range(int(dur/L)+2):
    a=int(k*L*SR);b=min(n,int((k+1)*L*SR+2*SR));tt=np.arange(b-a)/SR
    env=np.minimum(1,tt/2.5)*np.minimum(1,np.maximum(0,(L+2-tt)/2.5))
    for m in PROG[k%4]:
        for det,pan in ((-0.12,0.3),(0.12,0.7)):
            fr=f(m)*(1+det/100);w=(np.sin(2*np.pi*fr*tt)+0.25*np.sin(2*np.pi*2*fr*tt)+0.08*np.sin(2*np.pi*3*fr*tt))*env*0.05
            out[a:b,0]+=w*(1-pan);out[a:b,1]+=w*pan
    for j in range(2):  # deux notes de piano légères par accord
        s=a+int((1.5+3.5*j+rng.uniform(0,0.6))*SR)
        if s>=n:continue
        m=PROG[k%4][rng.integers(1,4)]+12;tt2=np.arange(min(n-s,int(3*SR)))/SR
        w=np.sin(2*np.pi*f(m)*tt2)*np.exp(-tt2*1.6)*0.06;out[s:s+len(w),0]+=w;out[s:s+len(w),1]+=w
ir=np.exp(-np.arange(int(1.8*SR))/SR*3.0)*rng.standard_normal(int(1.8*SR))*0.02  # réverbération
for c in range(2):
    y=np.fft.irfft(np.fft.rfft(out[:,c],n+len(ir))*np.fft.rfft(ir,n+len(ir)))[:n];out[:,c]=out[:,c]*0.7+y*0.6
fade=int(3*SR);out[:fade]*=np.linspace(0,1,fade)[:,None];N=int(dur*SR);out=out[:N];out[-fade:]*=np.linspace(1,0,fade)[:,None]
out=out/np.abs(out).max()*0.9*10**(A.niveau/20)
tmp=tempfile.mkdtemp();mw=os.path.join(tmp,'musique.wav')
with wave.open(mw,'wb') as w:w.setnchannels(2);w.setsampwidth(2);w.setframerate(SR);w.writeframes((out*32767).astype(np.int16).tobytes())
fc="[0:a]asplit=2[voix][cle];[1:a][cle]sidechaincompress=threshold=0.015:ratio=5:attack=30:release=500[mus];[voix][mus]amix=inputs=2:duration=first:normalize=0[a]"
subprocess.run(['ffmpeg','-v','error','-y','-i',A.entree,'-i',mw,'-filter_complex',fc,'-map','0:v','-map','[a]','-c:v','copy','-c:a','aac','-b:a','192k','-movflags','+faststart',A.sortie],check=True)
print('écrit :',A.sortie,'| musique composée ici, libre de droits ; niveau',A.niveau,'dB')
