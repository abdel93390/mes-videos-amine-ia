# Décortiquer une vidéo plan par plan (rea-video, gratuit)

Outil GitHub gratuit (github.com/JuneYaooo/rea-video, licence Apache-2.0, usage commercial autorisé), découvert par l'élève
dans un Reel le 12/12/2026. Il découpe une vidéo en plans et dit pour chacun : filmé, IA, montage ou photo animée ;
sous-titres et leur moment (SRT), voix (humaine ou IA), musique (tempo), bruitages ; puis un plan pour la refaire
(groupes de plans à générer par IA, consigne en anglais par plan).

À quoi ça sert chez nous : refaire une pub IA concurrente (ou notre pub gagnante) avec le produit de l'élève.
Pour une simple traduction, la méthode habituelle suffit.

## Utilisation
```bash
bash outils/decortiquer-video/installer.sh            # 1re fois : ~3 min, 0 €
R=$HOME/.cache/rea-video-venv/bin/rea-video
$R decompose ref.mp4 -o out/ref --lang en --ocr-lang en   # ~3 min pour 31 s (1re fois : modèles ~400 Mo)
$R review out/ref                                         # tâches de relecture (images par plan)
# Claude regarde out/ref/storyboard.jpg et out/ref/shots/shot_XXX.jpg, remplit out/ref/review_answers.json
# (label_probs, evidence, description, narrative, replication.image_prompt / video_prompt_en)
$R apply-review out/ref --by Amine
$R summary out/ref/breakdown.json
```
Résultats : `out/ref/VIDEO.md` (résumé), `out/ref/video/timeline.md` (un plan par ligne), `out/ref/video/remake.md`
(groupes à générer + consignes), `out/ref/storyboard.jpg` (planche des plans), `out/ref/packaging/subtitles.srt`.

## À savoir
- Sans relecture des images, il ne sait pas dire « filmé ou IA » sur une vidéo téléchargée (recompressée) : toujours
  faire l'étape `review` (Claude voit les images, pas besoin de clé Gemini).
- Rapports seulement en anglais ou en chinois (`--lang en`) : résumer en français pour l'élève.
- La génération automatique (`remake-run`, Capsule Cinema) est PAYANTE : ne jamais la lancer sans l'accord de l'élève,
  coût annoncé. Pour générer, on préfère Kie / Higgsfield (déjà utilisés), avec les consignes de `video/remake.md`.
