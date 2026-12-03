# Agent « concurrents-monde »

Il analyse un produit en profondeur et trouve les boutiques et marques qui le vendent ou en font la pub en Europe, aux USA, au Canada et en Australie. Il rend :
- une carte des pays : 🔴 saturé, 🟠 possible, 🟢 libre ;
- les plus gros concurrents, avec leur prix, leur offre, leurs pubs et leurs accroches ;
- le prix du marché ;
- un tableau Google Sheet, avec une ligne par concurrent.

## Comment l'utiliser
- **Dans une session Claude Code avec ce dépôt** : il est chargé tout seul. Écrire par exemple « trouve tous les concurrents de ce produit : <lien> ».
- **Dans l'appli Claude (claude.ai)**, pour l'utiliser avec Chrome : ajouter le fichier `concurrents-monde.zip` dans les Skills de son compte (réglages de Claude, rubrique Skills). Refaire le zip après chaque amélioration : `cd .claude/skills && zip -r concurrents-monde.zip concurrents-monde`.

## Ce qu'il utilise
- **Gratuit** : bibliothèque de pubs Meta, recherche web, fiches Shopify, Chrome.
- **Payant (crédits TrendTrack)** : recherche par photo, ventes estimées, concurrents similaires. Il ne dépasse jamais le plafond donné au départ, et il annonce le coût avant de commencer.

## Ses limites
- Personne ne peut garantir de trouver 100 % des concurrents. Il trouve ceux qui font de la pub ou vendent en ligne de façon visible.
- Les dépenses de pub ne sont publiées que pour l'Union européenne. Aux USA, au Canada et en Australie, on n'a que des estimations.

Essais et coûts réels : `JOURNAL.md`.
