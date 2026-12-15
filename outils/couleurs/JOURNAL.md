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
