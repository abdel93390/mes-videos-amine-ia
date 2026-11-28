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
