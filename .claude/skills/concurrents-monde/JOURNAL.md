# Journal de l'agent « concurrents-monde »

Une entrée par produit analysé : date, produit, pays, crédits TrendTrack réels par étape, durée, ce qui a marché ou bloqué, ce qui a été changé dans le skill.

## 03/12/2026 : création
- Demande de l'élève : un agent qui analyse un produit en profondeur et trouve tous ses concurrents en Europe, aux USA, au Canada et en Australie.
- Construit à partir du skill « analyse-produit » (verdict France) : mêmes règles (aucun chiffre inventé, sources notées, plafond de crédits), élargi à 30 pays et 23 langues, avec la recherche par photo, les concurrents des concurrents et les marketplaces.
- Coûts TrendTrack connus d'après les outils : search_products 4 par produit, search_shops 4 par boutique, analyze_product 4 + 1,5 par pub, get_landing_page 2, TikTok et Google Ads 1 par pub. À mesurer au 1er essai : search_shops_by_image, search_ads, find_similar_shops, brief_competitor.
- Pas encore testé sur un vrai produit.

## 03/12/2026 : Shopify seulement, et les nouveaux
- Demande de l'élève : « que Shopify » (pas Amazon, pas les autres sites) et « tous les concurrents, même ceux qui viennent de lancer aujourd'hui ou hier ».
- Retirés : Amazon, marketplaces, recherche web de sites. Ajouté : test Shopify gratuit sur chaque domaine (`/products.json` répond 200 en JSON, ou en-tête `powered-by: Shopify`), testé ce jour : Allbirds et Gymshark oui, Decathlon non (404).
- Ajouté le filet D « nouveaux » : pubs TrendTrack vues depuis hier (`created_after`, `technologies` shopify), produits Shopify mis en ligne depuis hier (`published_after`), `product_launch_radar` 7 jours, pubs Meta commencées hier ou aujourd'hui, date `published_at` lue sur la boutique. Marque 🆕.
- Ajouté le mode suivi (seulement les nouveaux depuis le dernier relevé) et la proposition d'une vérification chaque jour.
- Limite : une boutique sans aucune pub n'apparaît dans aucun outil. Délai d'apparition dans TrendTrack à mesurer au 1er essai.

## 03/12/2026 : pubs actives seulement
- Demande de l'élève : seulement les produits qui ont déjà leurs pubs actives ; « quelqu'un qui n'est pas actif, ça m'intéresse pas ».
- Ajouté : test « pub active » à l'étape 3 (pub active pour CE produit le jour du relevé, sinon écartée), `min_active_ads` 1 dans `search_products` et `product_launch_radar`, arrêt de la recherche par photo dès que les résultats n'ont plus de pub active (ils arrivent du plus actif au moins actif : économie de crédits). Rendu : « écartés : N pas Shopify, M sans pub active ».
