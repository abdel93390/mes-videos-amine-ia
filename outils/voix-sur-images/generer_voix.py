#!/usr/bin/env python3
"""generer_voix.py <dossier> [voix_id] : lit <dossier>/voix/lignes.json ([{"id","debut","texte"}]) et génère avec
ElevenLabs les seules phrases sans fichier <id>.mp3 (cache : jamais payées deux fois). Pour refaire une phrase
modifiée, renommer son mp3 avant. PAYANT : script validé par l'élève avant."""
import json, os, sys, urllib.request
d = os.path.abspath(sys.argv[1]) + '/voix/'
voix = sys.argv[2] if len(sys.argv) > 2 else '6vTyAgAT8PncODBcLjRf'
total = 0
for l in json.load(open(d + 'lignes.json')):
    f = d + l['id'] + '.mp3'
    if os.path.exists(f):
        continue
    body = json.dumps({"text": l['texte'], "model_id": "eleven_multilingual_v2",
                       "voice_settings": {"stability": 0.45, "similarity_boost": 0.8, "style": 0.3, "use_speaker_boost": True}}).encode()
    r = urllib.request.Request(f'https://api.elevenlabs.io/v1/text-to-speech/{voix}?output_format=mp3_44100_128', body,
                               {'xi-api-key': 'cloud', 'Content-Type': 'application/json'})
    data = urllib.request.urlopen(r).read()
    open(f, 'wb').write(data)
    total += len(l['texte'])
    print(l['id'], len(l['texte']), 'caractères')
print('caractères payés cette fois :', total)
