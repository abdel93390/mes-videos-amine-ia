# Journal — couleurs

## v1 — 15/12/2026 (pubs châle chauffant Lovéa)
- Thermalpant 4666952690213134 (28 s, 14 plans) : rouge -> bordeaux (6 plans), bleu-gris -> beige (3 plans), vert citron -> vert (3 plans), 15 boutons « 45 » cachés. Masque lissé dans le temps (pas de scintillement des ombres). 1er essai : le vert prenait le rideau et le bureau -> zones autour de la personne.
- Thermallegs 2455697754961754 (23 s) : rouge cerise -> bordeaux sur toute la vidéo ; plan de nuit : le trottoir devenait rouge -> zone autour de la personne.
- Environ 15 images par seconde traitées (720x1280, 4 cœurs).

## v2 — 15/12/2026 : boutons lumineux -> bouton noir (comme le bouton de l'élève)
- Nouvelle règle `"led": true` : dans un disque (rectangle `zone` ou `zones` qui bouge), seuls les pixels vifs (lumière bleue, rouge, verte, orange) deviennent noirs ; la peau du doigt (peu colorée) et le tissu autour restent.
  - `"seul": "bleu" | "rouge" | "vert"` : une seule couleur de lumière (une lueur rouge « chaleur » sur le tissu, juste à côté, n'est pas touchée) ; `"amin"` règle le seuil du rouge (35 par défaut, 15 pour un rouge faible).
  - `"suivre": true` : le disque suit la lumière (selfie qui bouge) ; il prend la tache la plus PROCHE de la position d'avant, pas la plus grosse (1er essai : il sautait sur la lueur rouge voisine et peignait le tissu en noir).
  - `"Lmax"` : garde le doigt éclairé par la lumière (plus clair que la lentille).
- Testé sur Alyssa 1636685304240298 (30 s, IA) : bouton bleu, bouton rouge/violet/vert en gros plan avec le doigt, 6 boutons rouges suivis (stade, cheminée) -> tous noirs. Exemple : `exemple_regles_boutons_lumineux.json`.
- Pièges vus :
  - une règle `bouton` qui démarre 2 images AVANT un changement de plan prend le mauvais modèle et ne peint rien ensuite (61 images sans peinture) -> commencer la règle après la coupe (`scdet`) ;
  - doigt éclairé en rouge qui appuie sur le bouton : même avec `Lmax`, taches noires sur le bout du doigt -> laisser tomber ces 0,4 s dans le montage plutôt que d'abîmer le doigt ;
  - `--seul debut fin` réécrit TOUTE la vidéo, avec seulement ce passage traité : pour un essai, utiliser `--apercu`.
- Cœur emoji resté après Vmake (fixe, sur un plan qui bouge) : masque pris sur les pixels qui ne bougent pas pendant le plan (écart-type < 6), puis `cv2.inpaint` image par image : bien moins flou qu'un `delogo` rectangulaire.

## v3 — 15/12/2026 : séparer un châle camel de la peau, bouton suivi au contour
- Nouvelle clé `"angle": [a1, a2]` (degrés de la teinte, angle de (a, b) en Lab ; fondu `angle_doux`, 5 par défaut) : camel ≈ 60-67°, peau ≈ 34-50°, rouge vif ≈ 20-25°. Testé sur House of Aspen 1176104654985516 (camel -> beige, cuisine avec un visage tout près du col) : visage et mains intacts avec `"angle": [44, 86]` + petits rectangles `exclure` en V sous le menton.
- Nouvelle clé `"zone_bord"` (12 par défaut) : 0 = bord net, pour deux règles dont les zones se touchent (sinon un trait rosé apparaît à la jointure).
- Rouge vif -> bordeaux avec `"angle": [-10, 34]` (Thermalpant 1169965802293942, 39 s) : doigts, visages, chien et ongles intacts.
- Taches roses laissées par Vmake dans un châle camel : invisibles avant, très visibles une fois le châle en beige -> élargir l'angle de la règle du plan (`[40, 82]`) pour les prendre avec le châle.
- `suivre_bouton.py` : suit un bouton rond à contour noir image par image (en avant et en arrière depuis un instant où on donne x, y, rayon) et écrit des règles `led` « disque noir plein » (`chroma`/`Lmin` à -999) qui suivent le bouton. Marche quand le bouton a une icône blanche ou un anneau allumé sur un châle clair (al17 : icône blanche -> disque noir). Ne marche PAS sur un châle très sombre (bordeaux foncé) : là, règle `led` avec `"seul": "rouge"` et `"suivre": true`, arrêtée une image avant que la main passe dessus (sinon un anneau sombre reste sur la main).
- Écarté : changer un châle camel en beige quand le décor a la même teinte (canapé en cuir, murs crème, pull crème, granit) : le masque prend tout -> garder le camel et le dire à l'élève.
- `--seul` : ne sert qu'aux essais (les autres images ne sont pas traitées) ; toujours relancer la vidéo entière.

## v3.1 — 15/12/2026 : lumière orange sous un doigt, ordre des règles
- Nouvelle clé `"bmin"` pour les règles `led` : seulement les pixels bien jaunes/orangés (b - 128 > bmin). Thermallegs 2455697754961754 (anneau orange allumé + symbole, doigt posé dessus, châle bordeaux) : anneau a ≈ +47, b ≈ +49 ; doigt rosé a ≈ +27, b ≈ +26 ; châle a ≈ +30, b ≈ +19 -> `"seul": "rouge", "amin": 36, "bmin": 30` : doigt intact, anneau noir. Quand le doigt est parti : seuils plus larges (`amin` 10, `bmin` 20, `Lmin` 60) pour prendre aussi le symbole pâle du centre.
- Zones image par image : position et rayon de l'anneau mesurés à chaque image (`cv2.minEnclosingCircle` des pixels allumés, autour de la position d'avant), puis `"zones"` avec `w = h = 2 x rayon + 16`. Plus sûr que `"suivre"` sur un gros plan qui zoome (le disque suivi décentré laissait un arc orange).
- Ordre des règles : une règle `led` doit venir AVANT une règle `cible` qui couvre le même moment. Sinon le changement rouge -> bordeaux ternit d'abord l'anneau rouge allumé (a 62 -> 40) et la règle `led` ne le reconnaît plus (Thermalpant 1511914807513808, fin : anneau rouge + doigt).
- Même pub : rouge vif (a +43, b +26) -> bordeaux avec `"angle": [0, 46]`, et camel (a +15, b +35) -> beige crème avec `"angle": [58, 78]` sur le seul plan beige : mains, visages, boiseries et porte intacts.
- Écarté encore : camel de Luvane 1454915969976109 (même teinte que le sol en brique et le manteau de l'amie), châles « beige foncé » des pubs IA SnowPal / Alyssa / Thermallegs 2 (même teinte que la peau des visages, a ≈ +14, b ≈ +14) -> gardés et signalés à l'élève.

## v3.2 — 15/12/2026 : objet effacé (gomme), bouton qui clignote, rouge vin -> bordeaux brique
- Nouvelle règle `"gomme": true` (avec `"zones"`) : le disque de la zone est rebouché avec le tissu autour (`cv2.INPAINT_TELEA`). Cas : pub faite par IA (Lovesie 18) où un bouton apparaît tout seul sur le t-shirt de la personne. `"gris_max"` : les pixels plus clairs restent (châle clair ou fermeture éclair qui passe devant) ; 255 quand rien ne passe devant, sinon la gomme laisse une tache pâle ; 165 au bord du châle. Une ancienne règle `led` peignait un disque noir au même endroit : l'enlever.
- Bouton qui passe de « disque noir » à « logo gris » d'une image à l'autre (SnowPal 1166423765726005, boîte) : trous entre deux règles de suivi. Pour boucher : centre et rayon du bouton mesurés à chaque image (seuil gris < 70, fermeture 9x9, trous remplis, maximum de `cv2.distanceTransform` = cercle inscrit, sans attraper l'ombre voisine).
- Gros plan sur le bouton : un disque noir plein (`chroma`/`Lmin` -999) déborde sur le tissu et fait un halo flou. Mieux : zone = cercle inscrit, `"Lmin": 50, "Lmax": 165` (seulement le logo, plus clair que le bouton, plus sombre que le tissu) et `"noir"` = couleur médiane du bouton (ex. `[35, 131, 124]`) : bord du bouton net, logo presque invisible. Logo bleuté : 2e règle `"seul": "bleu"` (gain faible).
- Plan allongé par le montage (voix plus longue que le plan) : la fin repoussée dans la base n'était pas traitée (logo du bouton revenu sur la boîte, couvercle avec une marque sur 2 images). Toujours vérifier le message « allongé » du montage et traiter ou couper jusqu'à la nouvelle fin.
- Lumière rouge d'un bouton avec des doigts devant (Thermallegs 1833887134480169, mamie) : zones mesurées sur la lumière (`a - 128 > 32`), règle commencée après la fin de la règle « disque plein » (sinon le 1er masque, lissé avec un masque vide, ne peint qu'à 70 %), `"Lmax": 138` pendant que les doigts passent (doigts éclairés : a ≈ +24, L ≈ 145) ; la vieille règle `"suivre"` arrêtée avant les doigts (elle glissait sur la lueur des doigts).
- Châle rouge vin de la pub d'origine (McKie Rae 1023876057403638 : L 59, a +26, b +11 ; SnowPal : L 58, a +33, b +8) -> bordeaux brique de l'élève : changer la TEINTE seulement, presque pas la clarté (`"cible": [68, 159, 147]`, `"relief": 1.0`, `"angle": [0, 40-48]`, `"Lmax": 118-125`, `"tol": 18, "doux": 12`). Avec la vraie clarté du bordeaux (94, soit +35) : anneau sombre autour des zones chaudes orange du dos et carrés dans les ombres (compression de la source rendue visible). `Lmax` garde les visages.

## v3.2 (suite) — 15/12/2026 soir : première image de chaque scène, 2e lumière d'une pub IA
- Règles de bouton enchaînées scène par scène (Alyssa 1787856428940050) écrites « coupure + 0,01 s » : l'image
  exactement sur la coupure (ex. 7,067 s à 30 i/s) n'était prise par AUCUNE règle -> 1 image avec le bouton rouge
  allumé au début de 3 scènes. Faire commencer chaque règle à « coupure − 0,005 s » (la règle d'avant finit déjà
  avant). Contrôle : lister les règles dont `debut` tombe 0,005 à 0,15 s après une coupure de la base.
- Même pub (IA) : une 2e lumière rouge apparaît 5 images plus bas sur le châle (6,90-7,03 s) ; plan coupé avant.
- Bouton couleur du tissu (McKie Rae) : après le changement rouge vin -> brique, il devenait brique avec un anneau
  sombre. Petit bouton (rayon 20 px) : disque noir plein (`chroma`/`Lmin` -999, `"Lmax": 130` pour laisser la main
  qui passe devant), centre suivi sur l'anneau rouge allumé de la source image par image.
- Plans avec une capuche baissée (col très gros derrière la nuque, pubs IA SnowPal / Luvane) : gardés et signalés à
  l'élève (son châle a un col montant, pas de capuche) ; capuche sur la tête : plan retiré.

## v3.3 — 15/12/2026 soir : gomme « depuis » une image voisine (vrai tissu), visage protégé
- Couper le plan avant un défaut de la base ne suffit pas : le montage ALLONGE le plan tout seul quand la voix est plus
  longue (« plan 1 allongé : fin 6,85 -> 6,99 ») et le défaut revient (Alyssa 1787856428940050 : 2e lumière rouge,
  images 207-211, revenue dans 2 pubs). Corriger la base elle-même.
- Gomme lisse (`cv2.inpaint`) sur un châle à maille : tache lisse visible en gros plan, et tache rose si le halo de la
  lumière reste au bord. Nouvelle clé `"depuis": 6.8333` : le disque est repris dans l'image 205 (sans la lumière),
  recalé par corrélation de phase sur l'anneau autour du disque (le disque ne compte pas), fondu (`"fondu"`: 4 px).
  Disque de rayon = lumière + 10 px (halo compris). Résultat : plus rien de visible, même zoomé x2.
- Visage dans un plan rouge vin -> brique (McKie Rae, infirmière) : la règle `"angle": [0, 48]` rougissait le fard des
  paupières (h ≈ 45-54, L 105-130) ; le col reste à h ≈ 24-36, L 60-85. Sur les seules images avec le visage : règle à
  part avec `"angle": [0, 40], "angle_doux": 5, "Lmax": 115` -> paupières dans leur couleur, col toujours brique.
- Yeux abîmés par l'effacement du texte d'origine (sous-titre qui passait sur les yeux) : rien à recolorer ; plan de fin
  cadré sous le menton (`"cadre"` du montage).
- Bouton ajouté par l'IA sur un t-shirt gris uni (Lovesie 18, 11,83-12,27 s, le châle remonte devant) : suivi image par
  image (tache plus sombre que le t-shirt, fenêtre de 90 px autour de la position d'avant), gomme sans `"depuis"`
  (le bouton bouge avec le t-shirt : aucune image propre à reprendre). Au bord du châle, le rebouchage prenait du beige
  -> triangle clair. Nouvelle clé `"proteger_clair": true` : le clair gardé (`"gris_max"`) est remplacé par la couleur
  du t-shirt le temps du rebouchage, puis remis.

## v3.4 — 15/12/2026 soir : boutons d'origine gardés, « 45 » -> symbole marche/arrêt (correction de l'élève)
- Erreur : j'avais compris « moi, j'ai des boutons » comme « boutons noirs » et peint en noir toutes les lumières (rouge,
  orange, bleu, vert) et les symboles marche/arrêt, dans 12 bases. L'élève (photo entourée) : la lumière rouge et le
  symbole d'origine font « plus naturel » ; « Qui t'a dit de le faire en noir ? Quand tu comprends pas, tu me dis ».
- Corrigé : toutes les règles `"led"` retirées (copies gardées en `regles_noir.json` / `clean_noir.mp4`), bases
  recolorées sans elles, 16 pubs remontées. Lumières et symboles comme dans les pubs d'origine.
- Écran « 45 » (il n'a pas d'afficheur) : son choix = symbole marche/arrêt. Nouvelle clé `"dessin": "marche"` sur la
  règle `"bouton"` : chiffres repérés dans le disque (pixels > fond + 60 et > 110 ; allumé si plus de 3 %, éteint après
  3 images sous 1,5 %), disque sombre puis symbole (cercle ouvert en haut + trait, gris clair à la clarté des chiffres
  d'origine, dessiné 4 fois plus grand puis réduit, bord doux). Écran éteint, de profil ou de loin : rien ne change.
  Testé sur Thermalpant mamie + fille (15 boutons) : naturel, suit le bouton ; plan 12,2-13,5 s : le suivi partait sur
  une autre tache (« 45 » resté) -> `"exact": true`.
- Piège : sur SnowPal, des règles « écran » couvraient en fait un anneau rouge ALLUMÉ (pas de « 45 ») : le symbole
  le remplaçait. Règles retirées. Regarder chaque bouton (planche origine | sortie) avant de dessiner.
- Piège : un bouton peint dans une 2e passe à part (`regles_led.json` sur `clean_v1.mp4`, Thermallegs) n'apparaît pas
  dans `regles.json` : chercher tous les fichiers de règles avant de dire « plus aucun bouton noir ».

## v3.5 — 15/12/2026 soir : lumière rouge remise comme dans l'origine après le changement de couleur
- Une fois les points noirs retirés, la lumière rouge revenait ROSE SAUMON là où le châle passe de rouge vin / rouge vif /
  camel à bordeaux brique ou beige (McKie Rae, Thermalpant « vrais clients », House of Aspen) : la règle de couleur
  touche aussi la lumière (même teinte). Lovesie, SnowPal (menthe -> olive) : lumière presque inchangée.
- Nouvelle clé `"garder": true` sur une règle `"led"` : masque calculé sur l'image D'ORIGINE (mêmes seuils que pour
  l'éteindre : `"seul": "rouge"`, `amin`, `chroma`, `Lmin`, disque suivi), et ces pixels sont repris tels quels dans
  l'origine, par-dessus la couleur changée. Règle à mettre après les règles de couleur. Résultat : rouge vif identique
  à la pub d'origine, châle toujours dans la couleur de l'élève.

## texte_boite.py v1 — 15/12/2026 soir : boîtes vierges (nom de marque inventé effacé)
- Pub MyVando « cadeau pour maman » (Video_19) : la boîte tenue, le tas de boîtes et le couvercle portaient un nom de
  marque inventé par l'IA (« Bahchlens Nlechal Nahal ») + des petites lignes, et une tache grise d'ancien logo en haut.
- Essai 1 : papier = fond clair (> 165) -> le BOUTON et le col du châle imprimé effacés, bords de boîtes, sol à droite.
  Corrigé : papier = fond > 190 ET peu coloré (chroma < 9) ; grands dessins colorés (> 1 500 px) protégés avec 7 px
  autour ; petits dessins colorés (châle couché sur le dessus des boîtes) gardés (couleur moyenne > 10) ; bande de droite
  exclue avant 2 s. Lettres agrandies de 9 px et 2 passages : sinon un fantôme gris de chaque mot restait.
- Couvercle qui se lève (2,83-2,93 s, flou de bouger) : carton crème (chroma 14) refusé comme papier et écriture à
  peine plus sombre (15-20) -> règle à part : chroma_max 20, contraste 5, noyau 51, 3 passages, mains exclues.
- Tache grise d'ancien logo (2,2-2,8 s) : noyau 91, contraste 5 -> partie.
- Contrôle : images qui se suivent (pas de lettre qui clignote) + gros plan ×2 : il reste un voile à peine visible
  de la petite ligne la plus pâle, illisible. 100 images traitées en 12 s.

## 17/12/2026 : recolorer un châle de même teinte que la peau (essais CH08, CH09, CH11) — exemples rangés
- `recolorer.py` ne suffit pas quand le châle est rose pâle ou camel proche de la peau : le masque par couleur attrape visage, mains, cheveux, décor.
- Ce qui a marché sur des plans filmés normalement : segmentation MediaPipe (`selfie_multiclass_256x256`, fichier `seg.tflite` à télécharger depuis les modèles MediaPipe ; classe 4 = vêtement ; classes visage, peau, cheveux et accessoires exclues + dilatation 7 px), on garde la luminance D'ORIGINE (gain constant) et on ne change que a/b (+ très léger détail de teinte). Netteté mesurée (Laplacien) : égale ou meilleure que l'original. Scripts d'exemple (CH08 et CH09, coupes de plans et cibles Lab codées en dur, à adapter) : `exemples/recolorer_segmentation_CH08.py`, `exemples/recolorer_segmentation_CH09.py`. Non relancés depuis le dépôt (pas de `seg.tflite` ici).
- PIÈGE : ne JAMAIS flouter (même 1 px) avant de prendre la luminance : la texture gaufrée est écrasée (CH09 v3, « trop flou » dit l'élève).
- Limites : châle soulevé ou retourné (la segmentation le prend pour du fond, CH08 plan de 1 s), peau de même couleur que le châle (CH11 plans avion : taches roses, mains blanchies), liseré dentelé près des poignets. Dans ces cas : pas de solution automatique propre, l'original est gardé (règle « 100 % ou rien » du 17/12).

## 17/12/2026 : lumiere_rouge v1 (vidéo 31, pub Nonberry 1031996386610479)
- Demande de l'élève : son bouton ne s'allume qu'en rouge. Chez Nonberry : rouge, puis vert (10,5-11,2 s), bleu (11,3-12,8 s), et lumière bleue sur le canapé (22,1-24,6 s). Couper au vert laissait 1,1 s d'image pour « Un bouton, trois niveaux de chaleur. » (1,9 s) : image figée.
- Lumière verte/bleue passée au rouge d'origine (teinte 179), clarté et saturation gardées, seulement autour de la plus grande tache verte/bleue de la zone. 147 images changées, au plus 2 983 pixels par image ; hors de la lumière, identique au pixel près.
- 1er essai raté : la zone de la fin commençait trop haut et prenait le ciel bleu de la fenêtre (images 600-636) : rond rouge sur le ciel. Zone réduite (y à partir de 460) : corrigé. Toujours compter les pixels changés par image et regarder les images où rien ne devrait changer.
- Relancé depuis le dépôt : sortie identique image par image à celle utilisée pour la vidéo 31.
