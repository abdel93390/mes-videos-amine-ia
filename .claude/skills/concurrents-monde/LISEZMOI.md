# Agent « concurrents-monde »

Il analyse un produit en profondeur et trouve toutes les boutiques **Shopify** qui le vendent **avec des pubs actives, dont plus de 3 qui respectent tes critères** (400 000 vues ou plus, ou 60-70 €/jour ou plus depuis au moins 5 jours), en Europe, aux USA, au Canada et en Australie, **même celles qui l'ont lancé aujourd'hui ou hier** (marquées 🆕). Pas d'Amazon, pas de marketplace, pas d'autre site, et pas de boutique sans pub active. Il rend :
- les nouveaux concurrents 🆕 ;
- une carte des pays : 🔴 saturé, 🟠 possible, 🟢 libre ;
- les plus gros concurrents, avec leur prix, leur offre, leurs pubs et leurs accroches ;
- le prix du marché ;
- un tableau Google Sheet, avec une ligne par concurrent.

## Comment l'utiliser
- **Dans une session Claude Code avec ce dépôt** : il est chargé tout seul. Écrire par exemple « trouve tous les concurrents de ce produit : <lien> ».
- **Dans l'appli Claude (claude.ai)**, pour l'utiliser avec Chrome : ajouter le fichier `concurrents-monde.zip` dans les Skills de son compte (réglages de Claude, rubrique Skills). Refaire le zip après chaque amélioration : `cd .claude/skills && zip -r concurrents-monde.zip concurrents-monde`.

## Ce qu'il utilise
- **Gratuit** : bibliothèque de pubs Meta, fiches Shopify, test Shopify (`/products.json`), Chrome.
- **Payant (crédits TrendTrack)** : recherche par photo, pubs et produits Shopify vus pour la 1re fois hier ou aujourd'hui, ventes estimées, concurrents similaires. Il ne dépasse jamais le plafond donné au départ, et il annonce le coût avant de commencer.

## Ses limites
- Les boutiques sans pub active sont écartées exprès. Une boutique qui lance sa 1re pub apparaît en quelques heures dans la bibliothèque Meta, souvent le lendemain dans TrendTrack. Pour n'en rater aucune : la vérification chaque jour (mode suivi), qui ne cherche que les nouveaux.
- Ceux qui viennent de lancer ne peuvent pas encore avoir 5 jours de pub : ils sont dans « 🆕 à surveiller », à part.
- Les dépenses de pub ne sont publiées que pour l'Union européenne. Aux USA, au Canada et en Australie, on n'a que des estimations.

Essais et coûts réels : `JOURNAL.md`.
