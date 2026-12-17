# Journal

## 17/12/2026 : v1, vidéo 7 du châle (boîte « CozyKind »)
- Source `CHALE/vm/05_mamie/clean_vmake.mp4` (720x1280, 485 images), images 220 à 240 : petit logo rouge, bande floutée de l'ancien nom, et « CozyKind » écrit en clair sur les images 237 à 239 (pas vu sur la planche 1 image/seconde : toujours regarder image par image le passage d'une boîte).
- Zones choisies à la main pour chaque image ; remplissage « membrane » depuis le carton du bord (type P), ligne par ligne à l'image 240 (couvercle qui se soulève, type H), voile retiré sous le slogan en gardant les lettres (type F). Pas de grain ajouté (carton très lisse).
- Contrôle : 485 images, durée et son identiques ; relancé depuis le dépôt (`effacer_marque.sh`) : sortie identique à celle du premier essai, au pixel près ; seules les images 220-240 changent ; écart d'une image à l'autre dans la zone ≤ 2 niveaux (pas de scintillement).

## 17/12/2026 : v2, vidéo 31 du châle (pub Nonberry 1031996386610479, couvercle et notice « CozyKind »)
- Source `CH16/couleurs/nb10/clean_couleurs.mp4` (720x1280, yuv444p, 748 images). 102 images modifiées : couvercle 131-160, notice 162-215, bord gauche de la notice 223-242 (« d » final). Image 161 laissée (carte dans l'ombre, aucun nom visible).
- Ajouts : format de couleurs de la source gardé (`PIXFMT`), types `'M'`, `'V'`, `'L'` (masques image par image), correction d'un point noir (pixel isolé mis à 0), correction d'un plantage sur un carton sombre (aucun pixel au-dessus de 150).
- Contrôles : 748 images, durée et son identiques ; hors des 102 images, identique au pixel près ; aucun changement à plus de 3 pixels de la zone effacée ; texte gardé intact.
- Relancé depuis le dépôt : sortie identique image par image à celle du sous-agent (`clean_couleurs_sans_marque.mp4`). Sur l'exemple de la vidéo 7 (v1), écart d'au plus 1 à 2 niveaux, seulement dans la zone effacée (images 220-239) : invisible.
- Piège noté, pas corrigé : une source à cadence variable (`clean_vmake.mp4` de la vidéo 7 : 480 images, 29,7 i/s en moyenne) sort à 30 i/s constants, donc 485 images (5 doublées). Vérifier le nombre d'images avant de remplacer une base.
- Erreur de méthode : la vidéo 31 a été montée avec une sortie annoncée « prête », remplacée 2 min plus tard par le sous-agent (« d » trouvé en finissant ses contrôles) : il a fallu remonter et relivrer. Attendre le rapport FINAL avant d'utiliser une sortie.
