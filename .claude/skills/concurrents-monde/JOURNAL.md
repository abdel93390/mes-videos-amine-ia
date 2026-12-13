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

## 03/12/2026 : 1er essai, Glowscape (tableau qui brille, Neat Little Finds)
- Produit : https://neatlittlefinds.com/products/glowquest-light-up-drawing-kit (surface 61 × 91 cm qui brille, stylos lumière violette). Pays : tous. Plafond prévu : 300 crédits.
- **TrendTrack bloqué dès le 1er appel** : « API member quota is exhausted » alors que `check_credits` montrait 16 021 crédits pour l'espace (la part du membre est à part). 0 crédit utilisé. Tout fait en gratuit : Meta + fiches Shopify.
- Durée : environ 20 min (13 h 06 → 13 h 25, heure de Paris), dont 2 agents Meta en parallèle (9 min chacun, environ 70 recherches au total).
- Ce qui a marché : le nom « Glowscape » dans la bibliothèque Meta (48 pubs, toutes utiles) ; deviner le domaine depuis le nom de la page puis `/products.json` ; `/meta.json` pour le pays et la monnaie ; dates `published_at` pour retrouver l'original (Bolderglow, 2023) et les copies.
- Ce qui a bloqué : les phrases longues en anglais (bruit) ; pas de lien de destination dans l'outil Meta, donc 4 pages actives sans boutique vérifiée (ShopTrovely 43 pubs, Shoppsters, page « Glowscape », Sarah Johnson) ; pays de diffusion invisibles hors UE.
- Piège évité : en Europe, les « tableaux lumineux » étaient des tableaux LED en plexiglas (autre produit), repérés en regardant les photos (17 boutiques écartées).
- Résultat : 4 boutiques Shopify confirmées (Bolderglow, Neat Little Finds, Nooka, Magic Puffy), toutes aux USA ou au Canada ; Europe libre pour le vrai produit, sauf Shoppsters (PL/IT, non vérifié).
- Ajouté au skill : quota membre TrendTrack, bons mots Meta, 2 agents, recherche du domaine, `meta.json`, « même nom ≠ même produit », retrouver l'original, taux BCE, tableau introuvable dans le Drive.

## 03/12/2026 : plus de 3 pubs qui respectent les critères
- Demande de l'élève : garder une boutique seulement « s'il y a des ads actifs et s'il y a plus de 3 ads qui respectent les critères ». Ses critères (skills « analyse-produit » et « recherche-trendtrack-manuel ») : 400 000 vues ou plus, ou 60-70 €/jour ou plus avec au moins 5 jours de diffusion.
- Ajouté : règle, « Test critères » à l'étape 3 (durée par les dates de début Meta, gratuit ; vues et dépense par Reveal EU Spend ou TrendTrack), verdicts ✅ / 🟡 / ⏳ / ❌ / ❔, liste « 🆕 à surveiller » pour les nouveaux, colonnes du tableau.
- Appliqué au Glowscape (requêtes Meta par page, gratuites) : Neat Little Finds 10 pubs de 5 jours ou plus sur 12 (🟡) ; ShopTrovely 41 sur 43 (🟡, boutique pas trouvée) ; Bolderglow 0 sur 17, toutes relancées le 01-02/12 (⏳ jusqu'au 06-07/12) ; Shoppsters 3 pubs du jour (🆕) ; Magic Puffy 272 pubs, plusieurs produits, titres vagues (❔) ; Nooka plus aucune pub active à 13 h 30 (❌).
- Limite : toutes ces pubs visent les USA ou le Canada, où Meta ne publie ni vues ni dépense. TrendTrack toujours bloqué (quota de membre), revérifié à 13 h 30.
- Ajouté ensuite (demande de l'élève) : toujours donner, pour chaque boutique, le lien de la page produit et le lien de toutes ses pubs actives dans la bibliothèque Meta (`view_all_page_id`).

## 13/12/2026 : pubs pas encore refaites chez 3 concurrents connus (châle chauffant)
- Demande de l'élève : pour le châle chauffant (8 pubs déjà refaites d'après Norra Maison), lister les pubs de Norra Maison, Chodoo et The Golden Aura Co qui respectent ses critères et qu'il n'a pas encore utilisées. Plafond donné : 150 crédits TrendTrack. **Utilisés : 77.**
- TrendTrack `search_ads` avec `search_in: "domain"` (le domaine de la boutique), `status: active`, `min_days_running: 5`, `sort_by: reach`, `reach_period: total` : environ 1,5 crédit par pub renvoyée (20 pubs = 30 crédits). `scan_ad` sur une pub : 3 crédits. Les résultats sont triés par vues : quand la dernière pub de la page est trop petite pour passer les critères, même sur 5 jours, inutile de demander la page suivante.
- Chaque pub renvoie `media.mediaUrl` : la vidéo en 720x1280 se télécharge directement (`curl -L`), sans connexion. C'est deux fois plus net que les vidéos de la bibliothèque Meta récupérées avant (360x640).
- Piège : **comparer par les images, jamais par le numéro de pub.** Norra relance les mêmes vidéos sous des dizaines de numéros (913 pubs actives). Les 8 plus grosses pubs de Norra (jusqu'à 1,18 million de vues) étaient nos 8 vidéos déjà faites, sous d'autres numéros. Comparaison : une image toutes les 2 s, mises en niveaux de gris en 32x57, écart moyen ; moins de 0,1 = même vidéo. Puis une planche d'images à regarder, car un recadrage ou des textes différents trompent la mesure (la même vidéo chez Chodoo, recadrée, sortait comme différente).
- La bibliothèque Meta (`ads_library_search`) ne suffit pas pour ces gros annonceurs : au plus 50 pubs par recherche, les plus récentes, sans page suivante. Un agent a fait 33 recherches et n'a vu que 341 pubs Norra sur environ 1 900 annoncées. Il a vu seulement 3 pubs Chodoo, alors que TrendTrack en montrait 36 actives au 11/12.
- Les pubs Norra lancées les 07-08/12 avaient moins de 1 000 vues (tests) : TrendTrack les met en bas de liste, à juste titre.
- Résultat : 8 pubs pas encore faites. Une seule a des images entièrement nouvelles (Golden Aura, « maman voyageuse »). Les autres sont des variantes de nos vidéos : autre accroche et une partie des plans changés. Tableau dans son Drive : « Pubs concurrents à faire – châle chauffant (13/12) ».

## 13/12/2026 : même produit dans les autres pays (châle chauffant)
- Demande de l'élève : chercher, chez tous les annonceurs et dans tous les pays (USA, Royaume-Uni, reste de l'Europe), des pubs qui respectent ses critères et dont les images ne sont pas déjà dans ses 8 vidéos. Accord : « Tu peux dépenser », Meta et TrendTrack. **Utilisés : 338 crédits TrendTrack** (13 recherches), plus la bibliothèque Meta (gratuite).
- Mots qui ont marché, avec `keywords` (jusqu'à 10 mots, `keyword_mode: any`) : anglais « heated shawl / heated poncho / heated wrap / heated cape / wearable heated blanket » ; allemand « Wärmeschal / beheizter Poncho / Heizponcho / beheizbare Decke » ; italien « scialle riscaldato » ; espagnol « chal calefactable » ; néerlandais « verwarmde sjaal / verwarmde poncho » ; polonais « szal grzewczy / podgrzewany szal » ; hongrois « fűthető kendő » ; suédois et danois « värmesjal / varmesjal / uppvärmd sjal » ; finnois « lämpöhuivi ». Plusieurs langues dans la même recherche : un seul coût.
- Coût : 30 crédits pour 20 pubs, mais moins quand il y a peu de résultats (italien 8 pubs = 12, espagnol 7 = 11, polonais/tchèque/hongrois 10 = 15).
- `max_ads_per_brand` n'accepte que 1 (2 ou 3 = erreur) et ne diversifie pas vraiment.
- Pubs vues seulement aux USA ou en Suisse : vues = null, et le tri par vues les met tout en bas. Pour les trouver : `ad_countries: {include: ["US","CA","AU"]}` + `sort_by: mostDuplicates`. Beaucoup de copies (18 à 161) d'une pub qui tourne depuis 30 jours ou plus = elle vend. Verdict ❔ (vues non publiées).
- Pour l'allemand, `main_countries: ["DE","AT",…]` évite les pubs suisses de Norra (sans vues) qui remplissaient la page.
- Vérifier la plateforme : `/products.json` répond 200 sur Shopify ; Teachersvibes répondait 404 et sa page contient « Shoplazza » (pas Shopify).
- Résultat : les plus grosses pubs étrangères (Royaume-Uni : 930 000 et 654 000 vues) sont nos V7 et V2 reprises en anglais (V7 avec une nouvelle accroche Costco de 3 s). 8 pubs avec des images nouvelles : Thermallegs et Thermalpant (même société, 3 pubs, 87 à 188 €/jour), Teachersvibes (116 €/jour, Shoplazza), McKie Rae / wellisor.com (USA, angle « infirmières », 7 vidéos de 30 à 44 jours), Steashop (USA, images IA). Rien ne passe les critères en Pologne, Tchéquie, Hongrie, Roumanie, Espagne, Portugal, Grèce ni dans les pays nordiques, sauf des reprises de nos vidéos.
