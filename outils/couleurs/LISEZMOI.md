# Recolorer le châle d'une pub concurrente (0 €, sans IA)

Demande de l'élève (15/12/2026) : dans les pubs refaites, le châle ne doit avoir que SES 3 couleurs (beige, vert, bordeaux), et le bouton doit être un simple bouton noir (pas d'écran « 45° » ni de logo).

`recolorer.py` change la teinte du châle plan par plan, en gardant les plis et les ombres (seules la teinte et la clarté moyenne changent ; la doublure grise, la peau et le décor restent). Il peut aussi cacher l'écran ou le logo d'un bouton (disque sombre suivi image par image ; image où le suivi doute = rien de peint), et (v2) éteindre un bouton LUMINEUX (bleu, rouge, vert) : règle `"led": true`, voir `exemple_regles_boutons_lumineux.json`.

```bash
python3 outils/couleurs/recolorer.py source.mp4 sortie.mp4 regles.json --apercu dossier_apercus   # images avant | masque | après
python3 outils/couleurs/recolorer.py source.mp4 sortie.mp4 regles.json                             # vidéo sans perte
```
Couleurs de l'élève (Lab OpenCV 8 bits, mesurées sur ses photos détourées) : beige (215, 132, 140), vert (139, 126, 155), bordeaux (94, 159, 147).

Règles (`regles.json`) : voir l'en-tête du script et `exemple_regles_thermalpant.json` (rouge -> bordeaux, bleu-gris -> beige, vert citron -> vert, 15 boutons « 45 » cachés).

Bonnes pratiques (15/12/2026) :
- Repérer les plans (`ffmpeg -vf scdet=threshold=12`), une règle par plan.
- Couleur de départ : `lab` mesuré sur le châle (médiane 15x15), ou `echantillon` [t, x, y].
- Rouge vif / bleu : la couleur seule suffit. Couleur proche du décor (vert citron et bureau en bois, rouge et trottoir la nuit) : ajouter une `zone` autour de la personne.
- Bleu-gris très pâle : `tol` 8 maximum, sinon la doublure grise change aussi.
- Boutons : position au DÉBUT du plan ; si le bouton est près d'un doigt ou d'un visage, `"exact": true`.
- Toujours regarder les aperçus, puis une planche de la vidéo finie, avant de monter.
- (v3) Châle camel ou beige foncé près d'un visage : ajouter `"angle"` (teinte gardée, en degrés : camel ≈ 60-67, peau ≈ 34-50, rouge vif ≈ 20-25), voir `JOURNAL.md`.
- (v3) Bouton à icône blanche ou anneau allumé qui bouge : `python3 outils/couleurs/suivre_bouton.py video.mp4 "t0:t1:tm:x:y:R" > boutons.json`, puis ajouter ces règles à `regles.json` (tm : un instant où le bouton est à x, y, de rayon R).
- (v3.3) Objet en trop sur le châle (lumière, bouton ajouté par une pub IA) : règle `"gomme": true` avec `"zones"` et `"depuis": <t>` = une image juste avant (ou après) où l'objet n'est pas là. Le disque est repris dans cette image, recalé sur le mouvement et fondu : la vraie maille du tissu (sans `"depuis"`, rebouchage lisse = tache visible en gros plan).
