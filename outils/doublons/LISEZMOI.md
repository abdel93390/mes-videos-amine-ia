# Doublons : une nouvelle pub reprend-elle des images déjà faites ?

Gratuit, tourne sur la machine. Avant de refaire un lot de pubs concurrentes, il repère les vidéos qui reprennent des plans d'une pub déjà faite. Ces pubs ne sont pas à refaire : on le dit à l'élève.

```bash
python3 outils/doublons/doublons.py <dossier des nouvelles vidéos> <vidéos ou dossiers déjà faits…>
python3 outils/doublons/doublons.py --paires <nouvelle.mp4> <déjà_faite.mp4> paires.jpg
```

- Sortie : pour chaque nouvelle vidéo, le pourcentage d'images déjà vues, et les 3 vidéos de référence qui en contiennent le plus, avec les moments.
- `--paires` fait une image côte à côte (nouvelle | déjà faite) des images trouvées : à regarder avant de conclure. Au-dessous de 3 images, c'est souvent une fausse ressemblance.
- Il reconnaît une image même recolorée, recompressée ou sous-titrée : il compare seulement la bande du milieu, en petite taille.
- Comme référence, donner les SOURCES et les bases de TOUTES les vidéos déjà faites, pas seulement celles mises en ligne.
