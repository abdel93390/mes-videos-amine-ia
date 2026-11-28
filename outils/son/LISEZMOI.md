# Son : niveau des réseaux sociaux

`niveau.sh` met le son d'une vidéo finie à **-14 LUFS** (le niveau qu'Instagram, Facebook et TikTok visent), sans toucher à l'image (`-c:v copy`, aucune recompression).

```bash
bash /home/user/mes-videos-amine-ia/outils/son/niveau.sh travail/<REF>/<video>.mp4 travail/<REF>/<video>_son.mp4
```

- Gain **constant** + limiteur de crêtes : l'équilibre voix / fond du montage ne bouge pas.
- Le script affiche le niveau avant / après, la crête vraie et un contrôle : le gain doit rester presque le même partout (écart 5 %-95 % de 1 dB environ). Un écart plus grand veut dire que le limiteur travaille trop : baisser un peu la voix forte au mixage plutôt que de forcer.
- À lancer en dernier, sur la vidéo finie, avant l'envoi. Durée : environ 1 min pour 4 min de vidéo.
- 0 €, tourne sur la machine.

# Voix « dans la pièce » : `piece.py`

Les voix de synthèse sonnent « studio », trop sèches à côté de l'image : c'est ce qui trahit un doublage. `piece.py` refait le mixage exactement comme `mix.py` de la méthode (même fond, mêmes niveaux), mais ajoute à chaque phrase l'acoustique du lieu où elle est dite : écho de la pièce, premières réflexions sur les murs, et pour l'extérieur une coupe des graves.

1. Noter les lieux de la vidéo (secondes) dans `travail/<REF>/lieux.json` en regardant une planche d'images :
   `[{"de": 0, "a": 34, "lieu": "dehors"}, {"de": 34, "a": 180, "lieu": "grande_piece"}, {"de": 205, "a": 260, "lieu": "piece"}]`
   Lieux : `dehors`, `grande_piece` (cuisine, séjour), `piece` (salon, chambre), `petite_piece` (voiture, salle de bain), `studio` (rien).
2. `python3 /home/user/mes-videos-amine-ia/outils/son/piece.py travail/<REF> travail/<REF>/lieux.json --force 1 --sortie travail/<REF>/mix_piece.wav`
   `--force 1` : réglage conseillé ; `1.8` : plus marqué ; `0.5` : plus discret.
3. Faire écouter un essai de 15 s à l'élève (actuel / léger / marqué, au même volume) avant de l'appliquer.
4. Copier le mix choisi en `mix.wav`, `rendu.py`, puis `niveau.sh` sur la vidéo finie.

Vérifié : avec une liste de lieux vide, le résultat est identique à `mix.py` (à l'échantillon près).
