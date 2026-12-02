# Accroches, bandeau d'offre, plans repris (vidéo déjà finie)

Pour une pub déjà finie (1080x1920), sans refaire le rendu : on ne réencode que les plans touchés avec
`../remplacement-pot-wan/remplacer_plans.py` (le reste de la vidéo et le son sont recopiés tels quels).

- `titres.py` : dessins. `accroche(["ligne 1", "*mot* rose"])` = carte blanche arrondie, texte foncé, mot entre étoiles en rose Betalia (216,27,96) ;
  `bandeau("2 achetées + 1 offerte")` = pilule rose à bord blanc. Placés en haut (y = 330), sous la zone des boutons Reels/Facebook.
- `poser_titres.py video a b sortie.mkv accroche "ligne1|*mot* ligne2" [--sans-perte clip_fini.mkv:debut]` : pose l'accroche sur les images a..b
  (visible dès la 1re image : c'est la vignette du fil ; fondu de 5 images à la fin). `... bandeau "texte"` : « pop » d'entrée, fondu de sortie.
- `inserer_plans_propres.py video fiche.json a b sortie.mkv cible:source:n ...` : remplace des images par d'autres plans de la même vidéo.
  Les sous-titres français des images empruntées sont effacés avec le masque exact de leurs calques (fiche.rendu.textes) + LaMa,
  puis ceux du nouveau moment sont reposés. En 3 étapes (`ETAPE=masques`, puis `ETAPE=lama` dans l'env de l'effaceur, puis `ETAPE=finir`).

Exemple MYB3 v15 (02/12/2026) :
```
python poser_titres.py v14.mp4 0 104 acc_A.mkv accroche "2 gélules le matin…|*regarde* ce qui se passe" --sans-perte fin3_A.mkv:0
ETAPE=masques python inserer_plans_propres.py v14.mp4 fiche.json 816 935 base.mkv 848:105:40 888:1251:42   # puis lama, puis finir
python poser_titres.py base.mkv 0 119 offre1.mkv bandeau "2 achetées + 1 offerte"
python ../remplacement-pot-wan/remplacer_plans.py v14.mp4 v15_A.mp4 acc_A.mkv:0 offre1.mkv:816 offre2.mkv:1340 --crf 16
```

Règles :
- Pas de promesse de santé ni d'âge affirmé de la personne dans l'accroche (« Tu as plus de 40 ans ? », « tes jambes en coton ») : risque de refus Meta.
- Choisir le moment du bandeau où le haut de l'image est vide (le compteur de 0:20 de MYB3 était caché).
- Jamais un plan joué à l'endroit puis à l'envers pour boucher un trou (l'élève : « des mouvements bizarres ») : prendre de vrais plans qui collent à la voix.
