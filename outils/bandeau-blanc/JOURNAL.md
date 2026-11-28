# Journal du bandeau blanc

## v1 — 27-28/11/2026 (MYBEET, pub polonaise 3D de 8 min 23 → Betalia FR)
- Vmake aurait coûté environ 1 000 crédits. Aperçu montré à l'élève, puis test gratuit (voix polonaise + sous-titres français), validé.
- Sous-titres d'origine : 1 ligne à y 458-478 (360x640), parfois 2 lignes (444-489). Bandeau 1 ligne 450-485/487, 2 lignes 437-497, x 12-348, Space Grotesk 700 taille 19, noir.
- Recherche de lettres d'origine hors du bandeau sur la vidéo rendue : 89 images suspectes, toutes des objets du décor (beignets, machines, post-it), aucune vraie fuite.
- Les écrans titres noirs ne doivent pas avoir de bandeau (`--sans`).
- Outil rangé ici le 28/11 (detecter.py, bandeau.py), testé depuis le dépôt : même géométrie trouvée seule que celle réglée à la main.

## v2 — 28/11/2026 : option karaoké
- Demande de l'élève : des sous-titres « plus vivants », le mot prononcé surligné comme dans l'original polonais. `--karaoke R,G,B` : la ligne est écrite en 3 morceaux (avant, mot, après) placés au pixel près avec la largeur de la police ; mot actif = dernier mot commencé d'après l'alignement ElevenLabs.
- MYBEET 1080 : 236 sous-titres → 1 362 patchs de bandeau (un par mot), rendu sans ralentissement notable. Testé sur les 30 premières secondes : mots bien placés, rose Betalia (216,27,96) lisible sur le blanc.
