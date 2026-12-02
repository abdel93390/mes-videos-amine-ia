"""Images déjà étalonnées (npy BGR) -> sous-titres français de la v11 (images a0..) -> mkv. Usage : textes_npy.py entree.npy a0 sortie.mkv"""
import os, sys, json, numpy as np, cv2, subprocess
sys.path.insert(0,'/home/user/amine-monteur-video-ia/amine/scripts')
from rendu import texte_ombre
X=np.load(sys.argv[1]); a0=int(sys.argv[2]); sor=sys.argv[3]
T=json.load(open(os.environ['FICHE']))['rendu']['textes']; cache={}
def calque(t):
    k=(t['images'][0],tuple(t['lignes']),t['x'],t['y'],tuple(t.get('couleur',[255,255,255])))
    if k not in cache: cache[k]=texte_ombre(1080,1920,t['lignes'],t['y'],t.get('taille',46),t.get('graisse',700),tuple(t.get('couleur',[255,255,255])),tuple(t.get('couleur_ombre',[0,0,0])),tuple(t.get('decalage',[1,2])),t.get('flou',2.0),t.get('trait',3),t.get('x'),t.get('interligne',1.08),t.get('largeur',590),t.get('police'))
    return cache[k]
w=subprocess.Popen(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','bgr24','-s','1080x1920','-r','30','-i','-','-c:v','ffv1','-pix_fmt','bgr0',sor],stdin=subprocess.PIPE); nt=0
for i,g in enumerate(X):
    a=cv2.cvtColor(g,cv2.COLOR_BGR2RGB).astype(np.float32)
    for t in T:
        if t['images'][0]<=a0+i<=t['images'][1]: calque(t).pose(a); nt+=1
    w.stdin.write(cv2.cvtColor(np.clip(a,0,255).astype(np.uint8),cv2.COLOR_RGB2BGR).tobytes())
w.stdin.close(); w.wait(); print('écrit',sor,len(X),'images,',nt,'textes')
