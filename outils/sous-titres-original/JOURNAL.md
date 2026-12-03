# Journal — sous-titres au style d'origine

## 02/12/2026 — MB1470 v12, extrait 0-34,6 s à partir de l'original HD 720x1280
- Effacement : `fond_reel.py ... --echelle 2` (boîtes trouvées sur une copie 360x640), 1038 images en environ 4 min. Pull vert, pyjama à sapins, neige, bois : propres en 1:1.
- Lèvres : MuseTalk sur la base 720 (10 passages, 563 images, environ 2,3 s par image), recollées avec `outils/levres-ia/recoller_meme_taille.py` (grain de la barbe gardé).
- IA de netteté : `agrandir_rapide.py --int8` 720 → 1080, 1038 images en 12 min (0,7 s par image).
- Sous-titres : ce script, crf 20 final, son de la v10 (-13,9 LUFS). 20 Mo pour 35 s.
- Piège : tâche de fond lancée sans `timeout` → coupée au bout de 30 min, en pleine IA de netteté. Toujours donner 2 h.
- Karaoké demandé par l'élève après l'extrait (« c'est déjà bien ») : mot dit en couleur de la fiche, reste blanc, même ombre ; testé images 140, 300, 900, 990 : lisible sur pyjama clair et veste sombre.

## 03/12/2026 — MB1470 v14 : barre sombre (`--fond-sombre`)
- Demande de l'élève : refaire les sous-titres « avec la barre » (moins cher que Vmake : 0 € au lieu d'environ 520 crédits et 3-4 h).
- 1er essai avec `fond_sombre_fini.py` sur la v14 finie : refusé par moi, lettres grises ou coupées (« la troisième », « Prenez soin ») car l'ombre décalée du style d'origine y est prise pour du flou.
- 2e essai natif (ce script, `--fond-sombre sub_boxes_ok.json --produit 4955-5055,5285-5400,6816-7782 --depuis 6720 --fin 7619`) : lettres nettes, barre qui couvre la zone effacée, serrée sur les plans du pot et sous les bandeaux d'offre. Images 200 et 260 vérifiées depuis le dépôt.
- Réglages : opacité 0,8, marges 26/16 px, rayon 22 ; anciens sous-titres sans texte français : barre de la carte voisine si 20 images ou moins, sinon barre seule sur l'ancienne zone.
- `--test` s'arrête maintenant après la dernière image demandée (avant : lisait toute la vidéo).
- Vérification seconde par seconde de la vidéo entière : barre VIDE pendant moins d'une seconde à 0:32, 2:04, 2:35 (l'ancien sous-titre polonais durait plus longtemps que la carte française : 31 trous de 1 à 13 images). Corrigé : la carte la plus proche reste affichée (ou arrive plus tôt), 20 images au plus ; à égalité, celle d'avant reste (le texte déjà dit). Images 117, 474, 974, 1490 vérifiées.
