# Sous-titres karaoké sans bandeau (texte blanc à contour)

Quand les sous-titres d'origine ont été effacés (`outils/effaceur/`) et que les sous-titres français sont écrits en blanc à contour noir directement sur l'image (style « mots » de `rendu.py`), `karaoke.py` les passe en karaoké : le mot en train d'être dit s'écrit en couleur (rose Betalia 216,27,96 par défaut).
Avec le bandeau blanc : `outils/bandeau-blanc/bandeau.py --karaoke`. Sous-titres en mode « phrase » sans bandeau : `outils/rendu-1080/finir_karaoke.py` (une seule passe). Ici : mode « mots » (sous-titres courts).

```bash
python3 /home/user/mes-videos-amine-ia/outils/sous-titres-karaoke/karaoke.py travail/<REF> --plans_autre 4973-5038,6829-7347
python3 /home/user/mes-videos-amine-ia/outils/rendu-1080/rendu_memoire.py travail/<REF>
cp travail/<REF>/cues_final.json travail/<REF>/cues.json
python3 amine/scripts/controle.py travail/<REF> --planche
```

- Mêmes sous-titres que `rendu.py` (coupures, moments, police, taille, contour) : seul le mot dit change de couleur.
- `--plans_autre` : plans dont le fond a déjà la couleur du karaoké (photos du produit sur fond rose) : le mot dit y est en jaune (`--autre_couleur`).
- Les autres textes de la fiche (accroche…) sont gardés. `--annuler` remet les sous-titres blancs.
- Rendu obligatoire avec `rendu_memoire.py` (environ 1 000 morceaux de texte pour 4 min).
- Vérifier sur 3 ou 4 images (gros plan de la bande des sous-titres) avant le rendu complet : espacement des mots, couleur lisible sur chaque fond.

# Karaoké sur une vidéo FINIE (sous-titres déjà incrustés) : `karaoke_fini.py`
Sans dossier de travail : repère dans l'image chaque sous-titre (lettres blanches au contour sombre) et ses mots, et l'instant où chaque mot est dit.
```bash
curl -s https://api.groq.com/openai/v1/audio/transcriptions -H "Authorization: Bearer $GROQ_API_KEY" -F file=@son.mp3 -F model=whisper-large-v3 -F response_format=verbose_json -F "timestamp_granularities[]=word" > mots.json
python3 outils/sous-titres-karaoke/karaoke_fini.py finie.mp4 mots.json plan.json [--images 900 pour un essai]
```
- Écrit `plan.json` (boîte et instants de chaque mot, niveau des titres image par image) ; la couleur est posée par `outils/rendu-1080/repasser_en_hd.py --karaoke plan.json`.
- `--zone-sous-titres 1275,1445` : haut des lignes de sous-titres en 1080x1920 (les cartes, écrans de téléphone et la fin sont ignorés). `--titre-boite` : rectangle des titres (« JOUR 14 »).
- Écart lettres / mots : lettres 1 à 6 px, espaces 10 à 14 px (police DM Sans 49,5) : coupure à 8 px. « ? », « ! » séparés par une espace : collés au mot d'avant (le bas du signe est un petit point).
- Instants : mots Whisper rangés dans le sous-titre avec lequel ils se chevauchent le plus ; un mot étiré sur un silence est raccourci ; le 1er mot s'allume dès l'arrivée du sous-titre. Si le nombre de mots diffère, horloge par lettres.
- Toujours regarder 4 ou 5 images en gros plan (dont un sous-titre sur 2 lignes) avant le rendu complet.
- Contrôle avant le rendu : `python3 outils/sous-titres-karaoke/controle_debord.py finie.mp4 plan.json 0 <nb d'images>` liste les mots dont la boîte déborde du fond sombre (bout de blouse, stéthoscope pris pour un mot). `repasser_en_hd.py` ne colore plus que l'intérieur du fond sombre ; regarder quand même ces instants.
