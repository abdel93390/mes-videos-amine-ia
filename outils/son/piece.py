"""Voix « dans la pièce » : refait le mixage (comme mix.py de la méthode) en ajoutant aux voix françaises
l'acoustique du lieu de chaque scène (écho de la pièce, premières réflexions, coupe des graves pour l'extérieur).
Les voix de synthèse sonnent « studio », trop sèches à côté de l'image : c'est ce qui trahit le doublage.

Usage : python3 piece.py <dossier REF> <lieux.json> [--force 1.0] [--sortie mix_piece.wav]
  lieux.json : [{"de": 0, "a": 34, "lieu": "dehors"}, {"de": 34, "a": 180, "lieu": "cuisine"}, ...]
  (secondes de la vidéo ; une phrase prend le lieu où elle commence ; hors liste = « studio », sans effet)
  Lieux : dehors, grande_piece (cuisine, séjour), piece (salon, chambre), petite_piece (voiture, salle de bain), studio.
  --force : 1 = réglage conseillé ; 1.8 = plus marqué ; 0.5 = plus discret.
Ensuite : rendu.py avec ce mix (le copier en mix.wav), puis outils/son/niveau.sh sur la vidéo finie.
0 €, sur la machine, quelques secondes."""
import json,os,subprocess,sys,wave
import numpy as np
from scipy.signal import butter,sosfilt,fftconvolve
SR=44100
LIEUX={ # rt60 : durée de l'écho (s) ; humide : niveau de l'écho par rapport à la voix (dB) ; reflets : (de, à) en ms ; coupe : passe-haut (Hz)
 'dehors':      dict(rt60=0.30,humide=-24,reflets=(25,70),niv_reflets=-21,coupe=120),
 'grande_piece':dict(rt60=0.60,humide=-16,reflets=(6,35), niv_reflets=-15,coupe=80),
 'piece':       dict(rt60=0.42,humide=-19,reflets=(5,25), niv_reflets=-16,coupe=80),
 'petite_piece':dict(rt60=0.25,humide=-17,reflets=(3,12), niv_reflets=-13,coupe=90),
 'studio':      None}
ALIAS={'cuisine':'grande_piece','sejour':'grande_piece','salon':'piece','chambre':'piece','voiture':'petite_piece'}
def lire(f):
    w=wave.open(f);a=np.frombuffer(w.readframes(w.getnframes()),np.int16).astype(float)/32768;return a.reshape(-1,w.getnchannels())
def reponse(p,graine):
    """Réponse de la pièce (sans le son direct), énergie 1 pour la queue."""
    r=np.random.default_rng(graine);n=int(SR*p['rt60']*1.3);t=np.arange(n)/SR
    bruit=r.standard_normal(n)
    grave=sosfilt(butter(2,3000,'low',fs=SR,output='sos'),bruit);aigu=bruit-grave
    queue=grave*np.exp(-6.91*t/p['rt60'])+aigu*np.exp(-6.91*t/(p['rt60']*0.55))  # les aigus s'éteignent plus vite (air, tissus)
    pre=int(0.012*SR);queue[:pre]=0;queue[pre:pre+int(0.02*SR)]*=np.linspace(0,1,int(0.02*SR))
    queue/=np.sqrt((queue**2).sum());h=queue*10**(p['humide']/20)
    a,b=p['reflets'];k=r.uniform(a,b,8)/1000;g=r.uniform(0.5,1,8)*np.exp(-(k-a/1000)*25)
    for kk,gg in zip(k,g):h[int(kk*SR)]+=gg*10**(p['niv_reflets']/20)/np.sqrt(len(k))*(1 if r.random()>0.3 else -1)
    return h
def traiter(x,p,force):
    if p is None:return x
    x=sosfilt(butter(2,p['coupe'],'high',fs=SR,output='sos'),x)
    h=reponse(p,7)*force
    y=np.concatenate([x,np.zeros(len(h))]);y[:len(x)+len(h)-1]+=fftconvolve(x,h)  # la voix garde sa traîne d'écho après le dernier mot
    return y
def main():
    if len(sys.argv)<3:raise SystemExit(__doc__)
    d,lj=sys.argv[1],sys.argv[2];force=float(sys.argv[sys.argv.index('--force')+1]) if '--force' in sys.argv else 1.0
    sortie=sys.argv[sys.argv.index('--sortie')+1] if '--sortie' in sys.argv else os.path.join(d,'mix_piece.wav')
    f=json.load(open(os.path.join(d,'fiche.json')));an=json.load(open(os.path.join(d,'analyse.json')));lieux=json.load(open(lj))
    N=int(an['duree']*SR);out=np.zeros((N,2));cible=0.10
    st=os.path.join(d,'dm','htdemucs','full');m=f.get('mix',{})
    if m.get('fond','musique')!='aucun' and os.path.exists(os.path.join(st,'no_vocals.wav')):
        mus=lire(os.path.join(st,'no_vocals.wav'));n=min(N,len(mus));out[:n]=mus[:n]*float(m.get('niveau_fond',1.0))
    if os.path.exists(os.path.join(st,'vocals.wav')):
        v=lire(os.path.join(st,'vocals.wav')).mean(1);fr=[v[i:i+2048] for i in range(0,len(v)-2048,2048)];r=np.array([np.sqrt((x**2).mean()) for x in fr])
        if (r>0.02).any():cible=float(np.median(r[r>0.02]))
    compte={}
    for l in f['lignes']:
        mp3=os.path.join(d,'tts',l['id']+'.mp3');wav=os.path.join(d,'tts',l['id']+'.wav')
        if not os.path.exists(wav) or os.path.getmtime(wav)<os.path.getmtime(mp3):
            subprocess.run(['ffmpeg','-v','error','-y','-i',mp3,'-ar',str(SR),'-ac','1','-f','wav',wav],check=True)
        x=lire(wav)[:,0];mk=np.abs(x)>0.02
        if mk.any():x=np.clip(x*cible/np.sqrt((x[mk]**2).mean()),-0.98,0.98)
        fe=int(0.008*SR);x[:fe]*=np.linspace(0,1,fe);x[-fe:]*=np.linspace(1,0,fe)
        lieu='studio'
        for z in lieux:
            if z['de']<=l['debut']<z['a']:lieu=ALIAS.get(z['lieu'],z['lieu'])
        compte[lieu]=compte.get(lieu,0)+1
        x=traiter(x,LIEUX[lieu],force)
        i=int(l['debut']*SR);e=min(N,i+len(x));out[i:e,0]+=x[:e-i];out[i:e,1]+=x[:e-i]
    pic=np.abs(out).max()
    if pic>0.98:out=out/pic*0.97
    o=wave.open(sortie,'wb');o.setnchannels(2);o.setsampwidth(2);o.setframerate(SR);o.writeframes((np.clip(out,-1,1)*32767).astype(np.int16).tobytes());o.close()
    print(f"{sortie} écrit ({N/SR:.2f} s, force {force}, phrases par lieu {compte}, crête {pic:.2f}{' normalisée' if pic>0.98 else ''})")
if __name__=='__main__':main()
