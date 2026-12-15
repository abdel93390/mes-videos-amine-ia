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
