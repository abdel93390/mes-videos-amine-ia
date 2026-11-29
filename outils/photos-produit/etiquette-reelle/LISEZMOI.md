# Étiquette « réelle » : garder le flacon du concurrent, effacer SES informations, poser LES NÔTRES

Méthode demandée par l'élève (29/11/2026) : « normalement tu prends le flacon, tu effaces les informations du concurrent et tu mets les miennes ».
Bien meilleure qu'une étiquette collée par-dessus (même enroulée) : on garde la vraie forme, la vraie lumière, les vrais reflets du flacon.
Quand les deux étiquettes ont la même mise en page (marques « blanches » du même fabricant : MyBeet → Betalia), c'est presque parfait.

Scripts écrits pour MYBEET 1435027404874910 (plan de fin 9871-10109, base 720 `net_hd.mp4`), à adapter (chemins, numéros d'image) :
1. `1_effacer_ref.py` — image de référence où le flacon est le plus grand : repère le rose de l'étiquette et le bandeau blanc,
   masque des informations (texte blanc = vert nettement au-dessus du fond rose local, pastille entière, trous remplis, +5 px ;
   éléments du bandeau = pixels non blancs), efface avec LaMa → étiquette vierge (ronds décoratifs, lumière, courbure gardés).
2. `2_poser_infos.py` — pose les informations de la photo produit : pour chaque colonne, haut du rose et haut/bas du bandeau mesurés
   sur le vrai flacon (ellipses), horizontal en arcsin (cylindre). Éléments blancs sur le rose : opacité = blancheur de la photo
   (le texte rose de la pastille laisse voir le rose dessous) ; éléments du bandeau : opacité = non-blancheur. Blanc 228, lumière de
   l'étiquette d'origine. Pièges : liseré blanc du haut de la photo (commencer 10 px plus bas), bords (|u| < 0,965), bas du bandeau
   pris sur les côtés roses (sinon la gélule posée devant le flacon sur la photo est copiée).
3. `3_suivre_plan.py` — pose l'étiquette refaite sur chaque image : position lissée du flacon (`fix/geo_lissee.json` de
   `exemples/flacon_ancre_MYBEET.py` : haut du rose, centre, largeur), agrandissement + déplacement, inclinaison mesurée sur le bord
   GAUCHE de l'étiquette quand la main la tient (les doigts couvrent le côté droit), ramenée à 0 quand le flacon se pose ;
   lumière = un seul gain d'intensité (un gain par couleur donnait du bleu sur le blanc) ; flou si plus petit que la référence ;
   flou de bougé ; doigts gardés. Le suivi automatique (SIFT/ECC depuis la référence) se perdait quand le flacon devient 3 fois
   plus petit : ne pas l'utiliser pour un zoom.
Puis : netteté IA sur l'extrait (`ia-nettete/agrandir_rapide.py`, calibrage int8 copié), et `rendu-1080/finir_karaoke.py --inserer`.
