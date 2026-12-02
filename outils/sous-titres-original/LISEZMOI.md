# Sous-titres au style de la pub d'origine (gratuit)

L'élève veut des sous-titres français **comme ceux de la pub d'origine** : texte blanc, petite ombre noire décalée, sans cadre ni fond, **en karaoké** : le mot dit s'allume en couleur (rose de la fiche), le reste en blanc (MB1470, 02/12/2026 : la v11 « fond sombre » refusée).
Pour que ce soit possible sans fond, il faut une base où les anciens sous-titres sont vraiment effacés sans flou : partir de la **vidéo HD** d'origine, effacer avec `outils/fond-reel/` (vrai fond des images voisines, LaMa seulement où ça bouge), lèvres (`outils/levres-ia/`), puis IA de netteté en 1080.

## Utilisation
```bash
python3 outils/sous-titres-original/sous_titres_original.py base_1080.mp4 fiche.json sortie.mp4 --debut 0 --test 140,300   # images d'essai
python3 outils/sous-titres-original/sous_titres_original.py base_1080.mp4 fiche.json sortie_video.mp4 --debut 0 --crf 20  # vidéo (sans son)
```
Puis ajouter le son (`-c:v copy`), sans recompresser l'image.
- Textes repris de la fiche : `rendu.textes` (entrées karaoké → cartes de sous-titres, accroche sans karaoké), `rendu.patches` (« Généré par IA », bandeaux d'offre).
- Police : `outils/polices/Montserrat-SemiBold.ttf` (OFL).
- Toujours comparer une image d'essai avec l'original, au même endroit, en grand (style, hauteur, taille), avant toute la vidéo.

Recette complète MB1470 HD (extrait 0-34,6 s, 02/12/2026) : `JOURNAL.md`.
