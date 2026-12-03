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

# Karaoké sur une vidéo finie dont on a la FICHE : `mots_par_police.py` (le plus sûr)
Quand les sous-titres de la vidéo ont été écrits par le rendu de la méthode (fiche avec `lignes` et `rendu.sous_titres`) :
pour chaque phrase affichée, l'outil réécrit les morceaux possibles du texte avec la même police et la même mise en page,
et garde celui qui recouvre le mieux les lettres vues. Boîtes des mots exactes, même si une main ou la craie cache une partie.
```bash
python3 outils/sous-titres-karaoke/mots_par_police.py <avec_fond.mp4> <sans_fond.mp4> <fiche.json> <transcription.json> plan.json
python3 outils/rendu-1080/fond_sombre_fini.py <sans_fond.mp4> sortie.mp4 --origine <pub d'origine> --fond-sur-produit --serre --karaoke plan.json
```
- `avec_fond` : même vidéo avec un fond sombre derrière TOUS les sous-titres, mots en blanc (sans karaoké) : la faire avec `fond_sombre_fini.py <sans_fond.mp4> avec_fond.mp4 --origine <pub d'origine> --fond-sur-produit --serre --crf 12` (FB1464 : la v17 n'avait pas de fond sur « pas, » et « ça, », absents du plan) ; `transcription` : Groq avec les mots.
- Sous-titre réécrit net sur un fond plein (le plus propre) : ajouter `--redessine` au rendu (voir `outils/rendu-1080/LISEZMOI.md`).
- Heure de chaque mot : mot de la voix apparié au texte ; un mot non entendu (« 1100 mg » écrit « mille cent milligrammes ») prend une heure répartie par lettres.
- Sans fiche : `mots_dans_fond.py` (mots repérés à l'image, moins sûr : main, craie et flacon le trompent).
