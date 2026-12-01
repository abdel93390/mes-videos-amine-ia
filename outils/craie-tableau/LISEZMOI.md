# Pubs « tableau noir » : mots écrits à la craie et étiquette du flacon refaits en français

Écrit pour la pub Betalia FB1464 (animation à la craie, 720x1280, 3 min 28) par une autre session, le 27/11/2026, rangé ici le 28/11/2026.
`craie_flacon.py` remplace, image par image :
- les mots écrits à la craie (texte d'origine → texte français, écrit au même rythme que la main, sans recouvrir la main ni le bras) ;
- l'étiquette du flacon concurrent par la photo de la fiche produit de l'élève (`outils/photos-produit/recuperer.py`).

Usage : `python3 /home/user/mes-videos-amine-ia/outils/craie-tableau/craie_flacon.py reglages.json src.mp4:src_fr.mp4 clean_vmake.mp4:clean_vmake_fr.mp4`
(les masques sont calculés sur la première vidéo et appliqués à toutes ; vidéos alignées image par image).
Réglages : voir `exemple_FB1464.json` (police, mots avec plan, rectangle, texte français, flacon). Police « craie » : `outils/polices/ArchitectsDaughter-Regular.ttf` (OFL).

À adapter avant usage : `W, H = 720, 1280` en haut du script (taille de la vidéo). Pas encore re-testé depuis le dépôt sur une autre vidéo : noter le premier essai dans `JOURNAL.md`.

## craie_ajout.py : ajouter un texte à la craie (offre, nom de la marque)
Écrit un nouveau texte à la craie au moment où la voix le dit (de gauche à droite, au rythme des mots), derrière la main, jusqu'à la fin du plan. Il se lance sur la base vidéo à n'importe quelle taille (positions en 720x1280, `echelle` 1,5 pour une base 1080).
`python3 .../craie-tableau/craie_ajout.py exemple_ajout_FB1464.json base.mp4 base_avec_craie.mp4`
Les images des mots viennent de `tts/<ligne>.json` (début de la ligne + temps du mot × 24). Avec cette police, le chiffre « 1 » ressemble à un « I » : l'écrire en lettres, ou tourner la phrase autrement (« LA 3ÈME OFFERTE »).

## craie_1080.py : refaire les mots APRÈS l'IA de netteté (texte net, sans restes)
`python3 outils/craie-tableau/craie_1080.py <craie_flacon.json> <source_720.mp4> <base_1080.mp4> <sortie.mp4> --zones vmake_zones.json`
- Même réglages que `craie_flacon.py` (même json) ; l'analyse (cadre, angle, progression, barres) se fait sur la source.
- Corrige : dernière lettre jamais écrite, restes des lettres d'origine autour des barres et croix, tache dans un mot, « 1 » qui se lit « I » (petit drapeau ajouté), bâton de craie abîmé dans la main.
- N'efface que ce qui n'est pas du tableau : le grain du tableau reste.
- **Toujours** faire `--test <fin de chaque plan>` et regarder chaque mot (haut = avant, bas = après) avant le calcul complet. Environ 40 min pour 3 min 28 s en 1080.

## Texte net par défaut (01/12/2026, FB1464 v12)
L'élève voyait encore « des flous » : c'étaient les mots français à la craie (« À FROID », « AJOUTE AU PANIER »), granuleux et adoucis (grain fort 0,45-1,0 et flou 0,45 x 1,5 px), à côté des mots d'origine nets et pleins. Repéré en comparant la netteté (laplacien par carrés de 80 px) de la vidéo finie et de la source agrandie : seuls les carrés des mots refaits étaient plus flous. `craie_1080.py` dessine maintenant le texte 3 fois plus grand puis le réduit (bords nets), avec un grain très léger (0,82-1,0). `--grain` redonne l'ancien rendu.
