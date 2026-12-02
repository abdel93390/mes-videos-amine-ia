# Journal — sous-titres au style d'origine

## 02/12/2026 — MB1470 v12, extrait 0-34,6 s à partir de l'original HD 720x1280
- Effacement : `fond_reel.py ... --echelle 2` (boîtes trouvées sur une copie 360x640), 1038 images en environ 4 min. Pull vert, pyjama à sapins, neige, bois : propres en 1:1.
- Lèvres : MuseTalk sur la base 720 (10 passages, 563 images, environ 2,3 s par image), recollées avec `outils/levres-ia/recoller_meme_taille.py` (grain de la barbe gardé).
- IA de netteté : `agrandir_rapide.py --int8` 720 → 1080, 1038 images en 12 min (0,7 s par image).
- Sous-titres : ce script, crf 20 final, son de la v10 (-13,9 LUFS). 20 Mo pour 35 s.
- Piège : tâche de fond lancée sans `timeout` → coupée au bout de 30 min, en pleine IA de netteté. Toujours donner 2 h.
