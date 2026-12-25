# Effacer des objets du décor (gratuit)

À quoi ça sert : enlever d'une vidéo un objet qui ne doit pas apparaître dans la pub de l'élève : citrouilles d'Halloween, sac imprimé, petit filigrane (« AI生成 »)… sans service payant. Même modèle que l'effaceur : **LaMa** (licence Apache 2.0, pubs autorisées).

## Utilisation
1. Installer l'effaceur une fois par session : `bash outils/effaceur/installer.sh`
2. Écrire un fichier de zones (exemple : `exemple_zones_monera_halloween.json`) :
   - `images` : plage d'images d'un même plan (numéros d'image, 30 i/s → seconde × 30)
   - `rects` : rectangles `[x0, y0, x1, y1]` en pixels de la vidéo
   - `mode` : `orange` (seulement les pixels orange vif dans le rectangle : citrouilles) ou `rect` (tout le rectangle : objet de n'importe quelle couleur, citrouille éclairée, filigrane)
   - `methode` : `fixe` (caméra fixe : un seul effacement par plan, recollé et recalé sur chaque image, sans scintillement) ou `image` (effacement refait à chaque image : objet qui bouge, filigrane sur des plans différents)
   - `marge` (pixels autour), `ctx` (taille du décor montré à LaMa, 64 par défaut)
3. Lancer (FILS = nombre de cœurs ; 1 à 3 si un autre calcul tourne) :
   `FILS=2 ~/.cache/effaceur/env/bin/python outils/effacer-objets/effacer_objets.py src.mp4 sortie.mp4 zones.json --modele ~/.cache/effaceur/big-lama.pt --apercu apercu.jpg`
   `--seulement 479-520` : n'écrit que ces images (essai rapide).
4. Toujours regarder des gros plans avant/après (zoom 1:1) de chaque zone, et montrer une image avant/après à l'élève avant de continuer.

## Limites
- Citrouille éclairée (jack-o'-lantern) : prendre `rect`, pas `orange` (l'intérieur jaune et la tige ne sont pas orange).
- Gros objet collé à une personne (sac + citrouilles au pied d'une femme assise) : LaMa laisse une tache floue → couper le plan.
- Temps : quelques minutes pour 800 images en 720x1280 si la machine est libre ; ne pas laisser torch prendre tous les cœurs quand l'effaceur tourne (FILS).

## Tout petits logos (bonnet, casque, écusson) : `nettoyer_petits.py`
Il efface image par image, sans LaMa : il repère les traits clairs ou sombres dans un petit rectangle (fixe, ou qui suit le mouvement), puis les remplit avec la surface autour. Le reste de l'image ne change pas (sortie sans perte). Source en 720x1280.
`python3 nettoyer_petits.py src.mp4 zones.json sortie.mp4` (exemple de zones : `exemple_zones_petits_logos_patinoire.json`, description des clés en tête du script).

## Grand décor derrière une personne (sapin, guirlande, couronne) : `decor_derriere_personne.py`
SAM2 (Apache 2.0) détoure la personne sur chaque image, LaMa refait une seule fois le décor de la zone, recollé partout où la personne n'est pas (caméra fixe). Sortie : images PNG par plan.
`~/.cache/effaceur/env/bin/python outils/effacer-objets/decor_derriere_personne.py base.mp4 out plans.json`
Plans : `{"nom": {"images":[a,b], "ap":i, "personnes":[{"i":{"pos":[[x,y]],"neg":[[x,y]]}}], "zones":[[[x,y],...]], "trou":"zone"|"tout", "reduit":2, "miroir":y0}}` (`ap` et les images des points comptés depuis le début du plan).
- Décor contre une porte ou un mur : `"trou":"tout"`. Grand sapin devant une fenêtre : `"trou":"zone","reduit":2` (sinon grosse bavure floue). Halo brumeux : `"miroir": y0` prolonge les vrais pixels du dessus.
- `REPRENDRE=1` réutilise le détourage et ne refait que le remplissage.
- `assembler_plans.py NN plan...` recolle les plans dans `NN/base.mp4` (original gardé dans `base_noel.mp4`).
- Environ 5 min par plan et 1 Go d'images pour 6 plans : surveiller la place (`df -h`).

## Retirer des sapins et guirlandes (caméra qui bouge, plusieurs plans)
1. `decor_sapins.py base.mp4 sortie plans.json` : comme `decor_derriere_personne.py`, avec en plus `homo` (caméra mobile),
   `occ` (objet qui passe), `garde` (zones intouchables), `crop` (recadrage), `bras`, `fond`.
2. `recadrer_plan.py base.mp4 sortie plans.json` : sort le décor du cadre (vrais pixels ; au-delà de 1,5x ça ramollit).
3. `remettre_images.py base.mp4 nouvelle.mp4 image_debut:dossier …` : remet les plans traités dans la vidéo (sans perte).
Toujours repartir de la vidéo d'origine non montée (garder une copie avant de commencer).
