# Journal de l'outil étiquette

## v1 (28/11/2026)
**Contenu :** collage de l'étiquette de la fiche produit sur le pot tenu en main (suivi de points Lucas-Kanade + homographie RANSAC, éclairage repris du pot d'origine, doigts gardés devant), effacement des lettres d'un pot qui tourne (enveloppe des taches roses, lettres claires bouchées par inpainting), remplacement du texte d'un bouton.

**Test :** pub MyBeet en polonais → Betalia en français (réf. MYB3, 85 s, 360x640, squelette 3D, livrée en 1080x1920).
- 8 plans collés (pot en gros plan dans la main, 3 pots posés sur le canapé) : l'étiquette suit bien le pot, doigts gardés.
- 6 plans effacés (pot qui verse des gélules au début, pot contre l'œil, micro-plan de 5 images à 82 s) : la marque ne se lit plus, il reste parfois une petite trace floue.
- 3 boutons « Kup teraz » → « Commander ».
- Temps : environ 10 min par vidéo 1080 traitée (src et clean_vmake).

**Pièges trouvés :**
- Sur le côté sombre du pot, le rose est foncé (98, 48, 69) : la détection du rose doit accepter R > 1,6 × V, pas seulement R − V > 80.
- Les doigts coupent l'étiquette en plusieurs taches roses : prendre l'enveloppe de chaque tache, pas seulement de la plus grande.
- Un micro-plan de 5 images (0,17 s) montrait encore la marque : toujours regarder les plans courts autour des coupes.
- Deux ffmpeg qui écrivent le même fichier en même temps donnent une vidéo abîmée.

**Reste à faire :**
- Courbure du cylindre (étiquette plate pour l'instant).
- Relevé automatique des coins de l'étiquette.

## v2 (28/11/2026, demande de l'élève : « beaucoup de flou… quand il prend ma boîte »)
- Mode `effacer` : la surface rose est refaite unie (lissée à partir du rose seul, ombre du pot gardée) au lieu de boucher les lettres une à une : plus de taches. Rose détecté plus largement (rose clair à contre-jour : R > 1,25 V).
- Mode `auto` pour les petits pots : détection de l'étiquette rose sur chaque image + suivi ; testé sur MYB3 : pots sur le canapé et sur les genoux suivis du début à la fin du plan (1 et 2 pots) ; pots qui dansent et pots minuscules : pas assez stables, laissés.
- Ordre trouvé : IA de netteté → effaceur v4 en 1080 → étiquette. Si l'effaceur passe après l'étiquette, il abîme les lettres de l'étiquette là où le sous-titre polonais la croisait (« 60 gélules », « 100 % végan », « FER | VITAMINE C »).

## v3 (29/11/2026) — retour de l'élève : « très mal fait », « tu la tiens pas bien »
Défauts de la v1/v2 vus à côté de l'original : étiquette rose fluo (photo studio) sur une scène aux roses doux, coins devinés à la main (trop étroite : bout de l'étiquette MyBeet visible à droite à 63 s), étiquette coupée sous le rose donc étirée de 1,5 fois en hauteur, plus nette que l'image, doigts en partie recouverts à 68 s.
`pot3.py` + `pots_v3.py` : repérage image par image, étiquette entière de la photo, couleur/ombre/douceur de la scène, doigts gardés (couleur des os). Testé sur les 10 plans de MYB3 (aperçus début/milieu/fin à côté de l'original).

## v3.1 (29/11/2026) — « plein de flous sur la boîte »
Mesure (variance du laplacien, étiquette d'origine dans la base IA contre étiquette posée) : gros plan 63 s 564 contre 144 (4 fois moins net), autres plans égaux. Cause : douceur fixe (photo réduite à 45 % puis agrandie), pensée pour une base 360 agrandie, trop forte sur une base passée à l'IA de netteté. Correction : réglage automatique par plan (`calibrer`), accentuation si la photo elle-même est trop douce, bord du masque 1,0 px au lieu de 1,6, grain du rose uni gardé loin des anciennes lettres (lettres fantômes visibles à 77 s).

## reelle.py — EN COURS, pas encore utilisable seul (29/11/2026, MYB3)
But (demande de l'élève, image de référence « concurrent | notre version ») : garder la vraie étiquette MyBeet et n'effacer que ses écritures, comme `photos-produit/etiquette-reelle/`, mais sur un pot qui penche (squelette).
- `fabriquer` marche très bien : étiquette redressée avec le quadrilatère du pot (image 1903), boîtes entières effacées par LaMa, textes Betalia en Poppins aux mêmes tailles → résultat proche de l'image de l'élève (`rect_1903_avant_apres.jpg`).
- `poser` : parfait sur le plan de référence (1889-1918), mais décalé sur les autres plans (le quadrilatère du rose change avec les doigts) : restes de lettres MyBeet. Calage ECC sur les lettres d'origine essayé : corrélation médiane 0,17-0,34, pas fiable. À faire : suivi par points (SIFT, comme `photos-produit/etiquette_en_main.py`) depuis une image de référence PAR PLAN, ou une étiquette « fabriquée » par plan.
- Leçon : l'élève trouve que 48 h pour une vidéo de 85 s, c'est trop. Proposer d'abord la méthode la plus simple qui marche (photo du produit en plan de coupe) avant de passer des heures sur le pot tenu en main.

## reelle.py — utilisé pour la v07 de MYB3 (29/11/2026)
Suivi par points SIFT (lettres MyBeet de la référence retrouvées dans chaque image, homographie RANSAC, images ratées interpolées, coins lissés) : bon sur les gros plans où le squelette tient la boîte (58, 63, 68, 74, 76 s : 203 images). Mauvais sur les petits pots et les plans à 2-3 pots : là, garder `pots_v3.py`. Assemblage par plages : `rendu-1080/remplacer_plages.py`.
Kie (nano-banana-edit, 4 crédits l'image) essayé pour refaire l'image du pot : décor et main parfaits, mais le texte de l'étiquette mal recopié (mots polonais gardés) : pas fiable pour une étiquette.
