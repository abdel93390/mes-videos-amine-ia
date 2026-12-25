# Journal – effacer-objets

## v1.1 – 16/12/2026 (pub Monera 1866286034525713, châle chauffant Lovéa)
Demande de l'élève : « retirer tout ce qui est Halloween » sur la meilleure pub concurrente (1,4 M de vues).
- Cheminée (images 302-388) : 3 citrouilles du manteau + 1 au sol, `rect` + `fixe` → briques propres, aucune trace.
- Boîte (400-478) : petite citrouille à gauche, `orange` + `image` (la boîte bouge devant) → disparue, légère tache brune peu visible.
- Porte (479-603) : citrouille sculptée en bas à droite, `orange` + `fixe` → propre.
- Filigrane « AI生成 » en bas à droite (302-603) : `rect` + `image`, marge 6 (avec marge 0, le cadre du filigrane restait).
- Plan dehors (sac « Halloween » + 2 citrouilles collés à la femme) : tache floue grise → plan coupé, comme les plans 8, 10 et 11.
- Première version (v1) : torch prenait tous les cœurs pendant que l'effaceur tournait → presque à l'arrêt ; v1.1 : `FILS` limite les cœurs (3 min au lieu de plus de 20).
Test depuis le dépôt : `--seulement 479-520` sur la même pub → 42 images, OK.

## 16/12/2026 (après-midi) : deux nouveaux cas
- **Rectangle flou fixe sur un tissu** (pub Luvane 1493724589525438, gros plan du bouton, images 265 à 288, source 720x1280) : un texte effacé par le concurrent laissait un rectangle lisse et flou sur la maille gaufrée. Zone `mode "rect"`, `methode "image"`, `marge 6`, deux rectangles pour suivre son décrochage ([102,204,612,262] et [102,258,572,311]). Résultat : la maille, la fermeture éclair et la mèche de cheveux continuent, sans tache ; la texture refaite bouge à peine plus que la vraie d'une image à l'autre, invisible à l'œil. À retenir : mesurer le plan sur la SOURCE image par image (le plan visé n'était pas celui annoncé).
- **Restes après la base Monera « sans citrouilles »** : en montant la pub, des citrouilles sont réapparues dans des passages non traités (boîte : jusqu'à l'image 411, puis à gauche aux images 422 à 433 et un filet orange jusqu'à 466 ; une petite sur le manteau de la cheminée). Avant de monter, regarder en grand CHAQUE passage utilisé, pas seulement l'aperçu.

## 16/12/2026 (soir) : contrôle de la pub Monera « sans citrouilles » livrée
- Zone trop étroite : la citrouille de la boîte allait jusqu'à x≈149 et la zone s'arrêtait à x=130 ; elle est restée entière aux images 422 à 431, puis un filtre l'a assombrie en bloc noir. Mesurer le bord de l'objet sur la SOURCE, à son plus grand, et prendre 10 à 20 px de plus.
- Filigrane « AI生成 » : avec la zone [586-686], un crochet du cadre restait (le cadre va jusqu'à x≈694). Prendre le cadre entier, plus la marge.
- Méthode `fixe` : le recalage mesure le mouvement dans une fenêtre autour de la zone. Si cette fenêtre contient un bandeau d'origine immobile, il trouve « aucun mouvement », et la pièce collée glisse sur le mur qui bouge (joints de briques cassés, jusqu'à 15 px). Prendre une fenêtre sans le bandeau, ou passer en méthode `image`.

## 16/12/2026 (soir) : logo d'un gobelet qui bouge (pub GoldenAura, vidéo 35)
- Logo montagne + marque + petit logo du bas sur un gobelet bleu tenu en main (source images 639 à 700) : LaMa image par image, un rectangle par image qui suit le gobelet. Propre après vérification de chaque image zoomée 2 à 4 fois.
- La détection automatique cadrait le logo seul et oubliait le début du mot à gauche (restes aux images 668 à 680, et le haut du logo à la 692). Agrandir le rectangle du côté du texte, puis revérifier chaque image.
- La source répète certaines images (doublons) : leur donner EXACTEMENT le même rectangle, sinon l'effacement scintille.

## 16/12/2026 (soir) : lettres sur un plateau en bois uni (pub Thermallegs, vidéo 36)
- Sur une surface unie et floue (bois du plateau), LaMa recrée des lettres fantômes différentes à chaque image (scintillement). Mieux : un dégradé lisse calculé sur le bois juste autour (polynôme de degré 2 ajusté sur un anneau autour du masque, en excluant les zones claires et le tricot), fondu au bord du masque : propre et stable.
- Police Poppins : pas de caractères chinois. Écrire « AI生成 » sur une image de contrôle donne des carrés vides : écrire « AI ».

## 17/12/2026 (nuit) : pub Wishhouse (vidéo 46)
- LaMa en pleine résolution, sur un masque qui suit la forme des lettres, laisse des « lettres fantômes ». Mieux : un masque rectangulaire autour du texte, ou LaMa en demi-résolution.
- Ciel de nuit (stade) : LaMa laissait une tache granuleuse. Mieux : un remplissage lisse (même méthode que le bois uni) auquel on ajoute le grain pris juste à côté dans l'image.
- Texte effacé sur un visage qui reste abîmé, sur l'écran de fin (« Grab it now! ») : on peut le cacher sous le bouton opaque « Je commande » au lieu de couper le plan. Le vérifier en gros plan 1:1 sur toute la fin : rien ne doit dépasser.

## 17/12/2026 (nuit) : tout petits logos de spectateurs (pub SnowPal patinoire, vidéo 50)
- Nouveau script `nettoyer_petits.py` : il efface de très petits logos ou lettres (bonnet, casque), image par image, sans LaMa.
  - Il repère les traits clairs (ou sombres) dans un petit rectangle qui peut suivre la tête, puis les remplit avec les pixels voisins (cv2.inpaint).
  - Le reste de l'image est recopié tel quel, sans perte.
  - Réglages : un fichier de zones (exemple : `exemple_zones_petits_logos_patinoire.json`).
  - Source en 720x1280.
- Résultat sur la pub : 3 logos effacés sans reste (bonnet gris qui bouge, écusson de bonnet blanc, casque). Il reste seulement une très légère ligne claire au bord du bonnet blanc, visible en zoom x2.
- Relancé depuis le dépôt le 17/12 sur la même source : il marche (sortie sans perte d'environ 460 Mo, à supprimer après usage).
- Usage : `python3 nettoyer_petits.py src.mp4 zones.json sortie.mp4`.

## 17/12/2026 (nuit) : pub Hiclise, boîte en métal (vidéo 42)
- Logo de couleur unie (dérive d'avion rouge à croix blanche, dérive bleue à fleurs) : LaMa met du ciel blanc à la place. Mieux : repeindre la zone avec la couleur médiane de la dérive, image par image.
- Écriture collée sous un sous-titre (nom du café sur la vitrine) : chercher le masque sur l'image déjà nettoyée du sous-titre. Sur la source, le contour noir du sous-titre cachait des bouts de lettres, et ils restaient visibles après l'effacement.
- Prix incrusté sur une copie de pub : si on a aussi l'originale sans le prix (même cadrage), recoller sa vraie image à cet endroit plutôt que d'inventer. Vérifier d'abord le décalage entre les deux (ici 0).

## 17/12/2026 : ChoosePulse « maman au fauteuil » (pub 44, 720x1280)
- L'effaceur a raté un mot seul sur la 2e ligne des sous-titres (« this », 12,6 à 14,6 s) : un rectangle LaMa sur ces images suffit. Toujours regarder la 2e ligne courte.
- Logo et nom de marque imprimés sur un sachet qui bouge (chocolat posé sur une table) : LaMa laissait une tache grise et une couture au bord. Mieux : repérer les traits fins, puis remplir avec un dégradé lisse (degré 2) calculé sur la surface crème autour, en suivant le sachet image par image (corrélation de phase par rapport à une image de référence). Vu en 1:1 : aucune lettre, seulement des nuances naturelles. Exemple : `exemple_degrade_sachet.py` (valeurs de cette vidéo à adapter ; testé depuis le dépôt avec `--test 826`).
- Un plan où un badge de marque apparaît en cours de route (lave-linge à 39 s) : couper avant plutôt qu'effacer.

## 17/12/2026 : ChoosePulse « bandeau prix » (pub 45, 720x1280)
- Grand bandeau fixe (« Black Friday Sale ONLY $39.95 ») posé toute la vidéo sur un fond qui bouge (visage, mur, salon) : ni le vrai fond des images voisines ni LaMa ne l'effacent proprement, il reste des contours de lettres. Plus net : recadrer pour faire sortir le bandeau de l'image (zoom x1,19 ici) ou le cacher sous notre fond noir OPAQUE.
- Carte blanche imprimée (marque et titre) : refaire en papier lisse toute la zone écrite, calculée sur un rectangle élargi ; avec le rectangle juste, une fine ligne apparaît à son bord. Les petites lignes illisibles et le code-barres peuvent rester.
- Le verrou commun des calculs lourds a fait attendre jusqu'à 35 min avec 4 agents : le compter dans l'heure de fin annoncée.

## 17/12/2026 : SnowPal « cloche » (pub 47, 720x1280)
- Grande accroche anglaise posée sur un visage qui bouge : l'IA laisse des lettres fantômes et des taches sur la peau. Solution propre : notre fond noir passé en opaque (alpha 255 au lieu de 215) sur ces plans, avec l'ancien texte vérifié au pixel sous le fond. Même leçon que la pub 45 (bandeau prix).
- Petit numéro fixe dans un coin (« 07 ») sur toute la vidéo : prendre le vrai décor dans les images voisines là où la caméra bouge peu (voiture), l'IA ailleurs, puis lisser les quelques images qui sautent.
- Pour le gros plan de preuve d'un texte blanc sur fond blanc, choisir une image où il se voit vraiment dans la source.
- Enseigne de magasin vue par une vitre de voiture la nuit : à chercher aussi (lettres rouges floues), même hors des sous-titres.

## 17/12/2026 : Thermalpant « papi et mamie » (pub 49, refaite à la place de Video_18)
- Petite étiquette à logo sur un bonnet qui bouge : l'outil de suivi existant a décroché. Ce qui a marché : suivi image par image par flux optique, avec des points posés à la main aux images difficiles, puis un aplat uni de la couleur de l'étiquette avec le grain du bonnet autour. De profil, l'étiquette devient une simple tache sombre (acceptable).
- Recolorer un poncho (vert sapin -> olive, rouge -> brique) sur des gradins : limiter la règle des ombres aux abords des grandes plages de la couleur, sinon une veste noire voisine prend la teinte par taches. Vérifier image par image peau, décor, gradins et vêtements voisins.
- Grand texte en haut sur une foule (Video_18 refaite) : un bandeau net couvre mieux qu'une grande zone refaite (Vmake avait rendu les visages de la foule flous).

## 17/12/2026 : Thermallegs (pub 48, refaite à la place de Video_14)
- Recolorer un châle framboise en bordeaux : la règle de teinte prend aussi les lèvres et les narines, même avec un angle de teinte étroit. Toujours protéger le visage image par image (ellipses + lèvres suivies), les mains, ongles, cheveux, fleurs du décor et les lumières du bouton, puis vérifier les lèvres en 1:1. Repères Lab pris sur la photo du produit de l'élève, règles par plan.
- Petits restes d'écriture au bord de l'image (notice sous le châle) : ils échappent au masque principal ; les chercher sur la vidéo finie en 1:1, bord compris.
- Couvercle et notice de marque en pleine page : couper le déballage plutôt que d'effacer de grandes zones.

## 24/12/2026 : décorations de Noël derrière les personnes (lot châle)
- Couronne sur une porte, sapin dans un salon, guirlande sur une terrasse : effacés avec `decor_derriere_personne.py` (contrôlé sur images avant/après).
- Dépôt : ne pas faire `git pull` dans la grosse copie (il a rempli le disque avec 15 Go de fichiers incomplets) ; cloner à part avec `--depth 1 --filter=blob:none --sparse`.

## 2026-12-24 : sapins derrière des personnes (châle, vidéo 8)
- Détourage 1 image sur 3 (`PAS=3`) : 3 fois plus rapide.
- LaMa redessine un sapin quand le ciel est derrière : `"copie"` (vrais pixels voisins, ou `"image"` = ciel d'un autre plan, `"ton"`), `"ombre"` (feuillage entre les barreaux).
- La plaque suit la caméra (zoom, déplacement) ; un long plan qui bouge : le couper en 3 plans.

## 25/12/2026 : châle, sapins retirés sur 14 vidéos (decor_sapins.py, recadrer_plan.py, remettre_images.py)
- Marche : salon, porche, rue enneigée ; fond refait une fois par plan puis recollé autour des personnes.
- Raté : repeindre un vêtement à motifs en uni (pantalon) : aspect « collé », bords dentelés. Ne pas le faire.
- Aplat foncé à la place d'un décor = boîte noire, refusé : refaire une vraie fenêtre ou un vrai mur.
