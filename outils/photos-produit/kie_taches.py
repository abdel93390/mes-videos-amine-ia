"""Lance des tâches Kie quelconques (vidéo ou image) et récupère le résultat : même suivi que kie_remplacer.py, mais le modèle
et ses réglages sont donnés tels quels (ex. Kling 4.0 « keyframe-to-video » : vidéo qui passe par plusieurs images validées).
Usage : python3 kie_taches.py taches.json dossier_sortie
taches.json : [{"nom": "k751", "model": "kling-4.0/keyframe-to-video",
               "input": {"prompt": "... @first_frame ... @keyframe_1 ... @last_frame", "duration": 6, "resolution": "720p",
                         "first_frame_url": "<adresse publique>", "keyframe_urls": ["..."], "last_frame_url": "..."}}]
- Prix Kling 4.0 (kie.ai, 03/12/2026) : images clés 28,5 crédits/s en 720p, 42,5 en 1080p ; durée 3 à 30 s (6 s -> 7 images au plus).
- Les numéros de tâche sont gardés dans dossier_sortie/taches_kie.json : relancer ne repaie pas. Accord de l'élève AVANT, coût annoncé.
- Clé Kie ajoutée par le réseau de la session (« Bearer cloud ») : aucune clé ici."""
import sys, json, time, os, subprocess
API = 'https://api.kie.ai/api/v1'
def kie(chemin, donnees=None):
    cmd = ['curl', '-s', '--max-time', '60', '-H', 'Authorization: Bearer cloud', '-H', 'Content-Type: application/json']
    if donnees is not None: cmd += ['-X', 'POST', '--data-binary', '@-']
    p = subprocess.run(cmd + [API + chemin], input=json.dumps(donnees).encode() if donnees is not None else None, capture_output=True)
    return json.loads(p.stdout or b'{}')
if __name__ == '__main__':
    taches, sortie = json.load(open(sys.argv[1])), sys.argv[2]
    os.makedirs(sortie, exist_ok=True); fid = os.path.join(sortie, 'taches_kie.json')
    ids = json.load(open(fid)) if os.path.exists(fid) else {}
    fait = lambda n: any(f.startswith(n + '.') for f in os.listdir(sortie))
    print('crédits Kie avant :', kie('/chat/credit').get('data'), flush=True)
    for t in taches:
        if t['nom'] in ids or fait(t['nom']): continue
        r = kie('/jobs/createTask', {'model': t['model'], 'input': t['input']}); tid = (r.get('data') or {}).get('taskId')
        if not tid: print(t['nom'], 'REFUSÉ :', r, flush=True); continue
        ids[t['nom']] = tid; json.dump(ids, open(fid, 'w'), indent=1); print(t['nom'], 'demandée', flush=True)
    reste = [n for n in ids if not fait(n)]; debut = time.time()
    while reste and time.time() - debut < 1800:
        time.sleep(15)
        for n in list(reste):
            d = kie('/jobs/recordInfo?taskId=' + ids[n]).get('data') or {}
            if d.get('state') == 'success':
                url = json.loads(d['resultJson'])['resultUrls'][0]; ext = os.path.splitext(url.split('?')[0])[1] or '.bin'
                subprocess.run(['curl', '-s', '-L', '--max-time', '300', '-o', os.path.join(sortie, n + ext), url], check=True)
                print(n, 'prête', d.get('creditsConsumed'), 'crédits', flush=True); reste.remove(n)
            elif d.get('state') == 'fail':
                print(n, 'ÉCHEC :', d.get('failMsg'), d.get('creditsConsumed'), flush=True); reste.remove(n)
    if reste: print('encore en cours :', reste, '(relancer le script plus tard)')
    print('crédits Kie après :', kie('/chat/credit').get('data'))
