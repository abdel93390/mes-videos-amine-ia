"""Remplace le produit du concurrent par celui de l'élève sur des images de plans, avec GPT Image 2 sur Kie
(image du plan + photo du produit -> même scène avec son produit ; 10 crédits l'image en 2K 9:16, environ 1 min).
Usage : python3 kie_remplacer.py taches.json dossier_sortie
taches.json : [{"nom": "plan_14170", "images": ["<adresse publique du plan>", "<adresse publique de la photo du produit>"],
               "consigne": "..."}]
- Les images doivent avoir une adresse publique : les pousser sur la branche de la session, puis
  https://cdn.jsdelivr.net/gh/abdel93390/mes-videos-amine-ia@<sha du commit>/<chemin>.
- La clé Kie est ajoutée par le réseau de la session (en-tête « Bearer cloud ») : aucune clé dans ce fichier.
- Les numéros de tâche sont gardés dans dossier_sortie/taches_kie.json : relancer le script ne repaie pas une image déjà demandée.
  Pour refaire une image (nouvelle consigne), supprimer sa ligne de taches_kie.json et son .png.
- Coût : demander l'accord de l'élève avant (10 crédits par image)."""
import sys, json, time, os, subprocess
API = 'https://api.kie.ai/api/v1'

def kie(chemin, donnees=None):
    cmd = ['curl', '-s', '--max-time', '60', '-H', 'Authorization: Bearer cloud', '-H', 'Content-Type: application/json']
    if donnees is not None: cmd += ['-X', 'POST', '--data-binary', '@-']
    p = subprocess.run(cmd + [API + chemin], input=json.dumps(donnees).encode() if donnees is not None else None, capture_output=True)
    return json.loads(p.stdout or b'{}')

def credit():
    return kie('/chat/credit').get('data')

if __name__ == '__main__':
    taches, sortie = json.load(open(sys.argv[1])), sys.argv[2]
    os.makedirs(sortie, exist_ok=True); fid = os.path.join(sortie, 'taches_kie.json')
    ids = json.load(open(fid)) if os.path.exists(fid) else {}
    print('crédits Kie avant :', credit())
    for t in taches:
        if t['nom'] in ids or os.path.exists(os.path.join(sortie, t['nom'] + '.png')): continue
        r = kie('/jobs/createTask', {'model': 'gpt-image-2-image-to-image', 'input': {
            'prompt': t['consigne'], 'input_urls': t['images'], 'aspect_ratio': t.get('format', '9:16'), 'resolution': t.get('resolution', '2K')}})
        tid = (r.get('data') or {}).get('taskId')
        if not tid: print(t['nom'], 'REFUSÉ :', r); continue
        ids[t['nom']] = tid; json.dump(ids, open(fid, 'w'), indent=1); print(t['nom'], 'demandée')
    reste = [n for n in ids if not os.path.exists(os.path.join(sortie, n + '.png'))]; debut = time.time()
    while reste and time.time() - debut < 900:
        time.sleep(10)
        for n in list(reste):
            d = kie('/jobs/recordInfo?taskId=' + ids[n]).get('data') or {}
            if d.get('state') == 'success':
                url = json.loads(d['resultJson'])['resultUrls'][0]
                subprocess.run(['curl', '-s', '-L', '--max-time', '120', '-o', os.path.join(sortie, n + '.png'), url], check=True)
                print(n, 'prête', d.get('creditsConsumed'), 'crédits'); reste.remove(n)
            elif d.get('state') == 'fail':
                print(n, 'ÉCHEC :', d.get('failMsg')); reste.remove(n)
    if reste: print('encore en cours :', reste, '(relancer le script plus tard)')
    print('crédits Kie après :', credit())
