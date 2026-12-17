# Recolorer le châle d'une pub concurrente (0 €, sans IA)

Demande de l'élève (15/12/2026) : dans les pubs refaites, le châle ne doit avoir que SES 3 couleurs (beige, vert, bordeaux).

**Boutons (correction de l'élève, 15/12/2026 au soir) : les garder comme dans la pub d'origine.** La lumière rouge allumée et le petit symbole marche/arrêt font « plus naturel » : ne JAMAIS les peindre en noir (« Pourquoi tu mets des points noirs ? Moi j'ai jamais demandé »). Seul l'écran « 45 » (il n'a pas d'afficheur) est remplacé, par le symbole marche/arrêt (`"dessin": "marche"`, v3.4). Une 2e lumière ajoutée par une pub IA est effacée (`"gomme"`). Un logo de marque : effacé, sans mettre le sien. Quand une consigne n'est pas claire : lui demander, ne pas décider seul.

`recolorer.py` change la teinte du châle plan par plan, en gardant les plis et les ombres (seules la teinte et la clarté moyenne changent ; la doublure grise, la peau et le décor restent). Il peut aussi remplacer l'écran « 45 » d'un bouton par le symbole marche/arrêt (suivi image par image ; image où le suivi doute = rien de peint). La règle `"led": true` (v2, éteindre un bouton lumineux) existe encore mais l'élève n'en veut pas : ne pas s'en servir pour ses pubs.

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
- (v3.4) Écran « 45 » : ajouter `"dessin": "marche"` à la règle `"bouton"`. Quand l'écran est allumé (chiffres clairs), le symbole marche/arrêt est dessiné à la place, clair comme les chiffres d'origine ; écran éteint ou bouton vu de loin : bouton d'origine. Avant d'en mettre un, vérifier que c'est bien un « 45 » et pas un anneau rouge allumé (à garder).
- (v3.5) Après un changement de couleur rouge / camel, la lumière rouge du bouton devient rose saumon : ajouter, APRÈS les règles de couleur, une règle `"led": true, "garder": true` (même zone et mêmes seuils qu'une règle `"seul": "rouge"`) : la lumière est remise exactement comme dans la vidéo d'origine. Comparer origine | sortie en gros plan.
- Toujours regarder les aperçus, puis une planche de la vidéo finie, avant de monter.
- (v3) Châle camel ou beige foncé près d'un visage : ajouter `"angle"` (teinte gardée, en degrés : camel ≈ 60-67, peau ≈ 34-50, rouge vif ≈ 20-25), voir `JOURNAL.md`.
- (v3) Bouton à icône blanche ou anneau allumé qui bouge : `python3 outils/couleurs/suivre_bouton.py video.mp4 "t0:t1:tm:x:y:R" > boutons.json`, puis ajouter ces règles à `regles.json` (tm : un instant où le bouton est à x, y, de rayon R).
- (v3.3) Objet en trop sur le châle (lumière, bouton ajouté par une pub IA) : règle `"gomme": true` avec `"zones"` et `"depuis": <t>` = une image juste avant (ou après) où l'objet n'est pas là. Le disque est repris dans cette image, recalé sur le mouvement et fondu : la vraie maille du tissu (sans `"depuis"`, rebouchage lisse = tache visible en gros plan).

## Effacer une écriture (nom de marque) imprimée sur une boîte blanche : `texte_boite.py` (0 €, sans IA)
Règle de l'élève (15/12/2026) : un logo ou un nom de marque à l'écran est effacé, la place reste VIERGE (jamais son logo).
```bash
python3 outils/couleurs/texte_boite.py base.mp4 sortie.mp4 regles.json --apercu dossier_apercu
```
- Repère, image par image, les traits gris plus sombres que le papier blanc autour (boîte tenue qui bouge et grossit,
  boîtes empilées, couvercle), et les rebouche avec le blanc autour. Le dessin coloré imprimé sur la boîte (le châle,
  son bouton) et les petits dessins colorés sont protégés. Rien d'autre n'est touché ; sortie sans perte.
- `--apercu` : une image sur 6 en « origine | masque rouge | résultat » : regarder que seul le texte est en rouge.
- Réglages et exemple commenté : en-tête du script et `exemple_regles_texte_boite.json` (3 règles : texte net ; grosse
  tache grise d'un ancien logo ; écriture floue d'un couvercle qui se lève, sur carton crème).
- Garder une copie de la base avant (`clean_avant_boite.mp4`), refaire la pub, puis montrer l'image avant | après.

## Lumière du bouton toujours rouge (`lumiere_rouge.sh`, v1 du 17/12/2026)
Le bouton de l'élève ne s'allume qu'en ROUGE (« Non seulement rouge », 17/12). Quand la pub concurrente montre les 3 niveaux en rouge, vert, bleu, ou une lumière bleue sur le châle :
1. Repérer les images où la lumière est verte ou bleue, et une zone qui contient la lumière mais PAS de ciel bleu, de jeans ou de sapin (sinon un rond rouge apparaît dessus).
2. Mesurer la teinte de la lumière rouge d'origine de la pub (pixels saturés et clairs autour du bouton ; 179 sur la pub Nonberry).
3. `bash outils/couleurs/lumiere_rouge.sh source.mp4 sortie.mp4 "312-395:380,440,720,720;655-747:420,460,640,620" 179`
4. Contrôle : nombre d'images et de pixels changés (rien hors de la lumière), gros plans avant | après, et une image où le doigt touche le bouton.
Seule la teinte change (clarté et saturation gardées) : le halo et l'anneau restent naturels. Couper la scène avant le vert laisse souvent trop peu d'image pour la phrase (image figée) : changer la couleur plutôt.
