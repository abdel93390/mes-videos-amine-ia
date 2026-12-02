# Remplacer le pot du concurrent par le tien, avec exactement les mêmes mouvements (Kie Wan 2.7 + finitions gratuites)

Pour une pub où un personnage tient le pot du concurrent : l'IA refait chaque plan produit avec ton pot, puis les outils d'ici remettent tout au propre
(sous-titres, temps, couleurs, rose de la marque, vraie étiquette, sous-titres français) et reposent les plans dans la vidéo finie sans toucher au reste.
Fait et vérifié le 02/12/2026 sur MYB3 (squelette, pot MyBeet -> Betalia).

## Étapes
1. **Morceaux de la source** (720x1280, 2 à 10 s, coupés sur des changements de plan ; un morceau trop court est allongé en tenant la dernière image) :
   `ffmpeg -i source.mp4 -vf "select='between(n\,A\,B)',setpts=N/30/TB,scale=720:1280:flags=lanczos" -frames:v N -an -r 30 -c:v libx264 -crf 12 morceau.mp4`
   Les pousser sur la branche de la session, puis adresse publique `https://cdn.jsdelivr.net/gh/<compte>/<dépôt>@<sha>/kie/morceau.mp4`.
2. **Kie `wan/2-7-videoedit`** : voir `exemple_requete_kie_wan.json` (photo du pot en `reference_image`, 1080p, 9:16). Coût : 24 crédits par seconde, durée arrondie en dessous.
   Un morceau de 9 s a échoué une fois (« upstream timed out », 0 crédit) : couper en morceaux de 5 s maximum.
3. **Effacer les sous-titres polonais** gardés par l'IA (LaMa, lettres seules) : `effacer_clip.py ia.mp4 eff.mkv N 1380 1760 [apercu.jpg]` (environnement `~/.cache/effaceur/env`).
4. **Remettre le temps de l'original** : l'IA démarre 2 à 4 images en avance et va environ 5 % trop vite, et peut décaler les coupes.
   `SOURCE_NPY=source_360.npy recaler.py ia.mp4 debut_source N recal.json` puis `recaler_appliquer.py eff.mkv recal.json base.mkv base360.mp4`.
5. **Finir le morceau** : courbe de couleur de la vidéo finie, rose de la marque sur les pots (l'IA rend un rose pâle), vraie étiquette si besoin, sous-titres français :
   `COURBE=courbe.npy FICHE=fiche.json finir_clip.py base.mkv debut_source fin.mkv [planche.jpg] [--coller config.json]`
6. **Reposer tous les plans d'un coup** dans la vidéo finie (seuls les morceaux entre images clés autour des plans sont réencodés, son recopié) :
   `remplacer_plans.py finale.mp4 sortie.mp4 finA.mkv:0 finB.mkv:1720 ...`

## Outils
- `rose_marque.py` : repère les étiquettes (taches roses qui contiennent du texte blanc, pas les gélules, la fermeture éclair ni les bracelets) et ramène leur rose au rose de la marque (mélange blanc/rose recalculé pixel par pixel, ombres gardées).
- `coller_etiquette.py` : pose la vraie photo de l'étiquette quand l'IA a gardé la même mise en page (cas des gros plans de face). Placement par points correspondants (bouts des mots, pastilles) sur une image de référence, suivi image par image par ECC (`etiquette_ecc.py`), couleurs et ombre de la scène, doigts gardés devant (seulement les doigts qui viennent du bord de l'étiquette). Exemple : `exemple_MYB3_coller.json`.
- `effacer_lettres_pot.py` + `lettres_pot.py` : efface les fausses lettres écrites par l'IA sur le pot (mode `rose_sur_blanc` : a bien marché pour un faux logo rose sur le côté blanc ; mode `blanc_sur_rose` / `bloc` : a laissé des taches qui clignotent, à ne pas utiliser tel quel).
- `textes_npy.py` : sous-titres français sur des images déjà étalonnées.
- `pots_v3_local.py` : copie de `etiquette/pots_v3.py` qui ne plante pas quand une zone n'a pas de pot.

## Pièges
- `outils/rendu-1080/remplacer_plan.py` plante sur la sortie « 0.000000, » de ffprobe : `remplacer_plans.py` d'ici corrige ça et pose plusieurs plans en un passage.
- Le seuil rose de `pot3.rose_mask` ne voit pas un pot rendu bordeaux par l'IA : passer d'abord par `rose_marque.py`.
- Une étiquette collée sans flou est 5 à 8 fois trop nette : `flou` 1,0 dans la config de collage pour égaler l'IA.
