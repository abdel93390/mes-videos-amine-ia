---
name: concurrents-monde
description: "Analyser en profondeur UN produit et trouver TOUTES les boutiques Shopify concurrentes qui le vendent AVEC DES PUBS ACTIVES en Europe (UE, Royaume-Uni, Suisse, Norvège), aux USA, au Canada et en Australie, y compris celles qui l'ont lancé aujourd'hui ou hier : prix, offres, pubs actives, date de lancement, ventes estimées, accroches, puis carte des pays saturés / libres et tableau Google Sheet. Uniquement des boutiques Shopify (pas d'Amazon, pas de marketplace, pas d'autre site) qui ont des pubs actives pour ce produit ET plus de 3 pubs qui respectent les critères de l'utilisateur (400 000 vues ou plus, ou 60-70 €/jour ou plus depuis au moins 5 jours). Utiliser quand l'utilisateur dit « trouve les concurrents », « qui vend ce produit », « qui vient de le lancer », « concurrence en Europe / aux USA / dans le monde », « fais la liste des concurrents », même sans le mot concurrent. Pour un simple verdict « je lance ou pas en France », le skill analyse-produit suffit."
---

# Concurrents Shopify d'un produit : Europe, USA, Canada, Australie

L'utilisateur vend des produits avec des pubs Meta. Il t'envoie **un** produit. Ton travail : comprendre le produit à fond, trouver **toutes les boutiques Shopify** qui vendent **le même produit avec au moins une pub active** dans les pays visés, **même celles qui l'ont lancé aujourd'hui ou hier**, puis lui dire où c'est saturé, où c'est libre, à quel prix ça se vend et avec quelles accroches.

## Règles de base
- **Shopify uniquement** (choix de l'utilisateur, 03/12/2026) : Amazon, marketplaces (eBay, Cdiscount, Allegro…) et sites qui ne sont pas sur Shopify ne l'intéressent pas. Ne pas les chercher, ne pas les lister. Chaque concurrent gardé passe le **test Shopify** (étape 3).
- **Pubs actives seulement** (choix de l'utilisateur, 03/12/2026 : « quelqu'un qui n'est pas actif, ça ne m'intéresse pas ») : une boutique compte seulement si elle a, le jour du relevé, au moins une pub active (Meta, ou TikTok) qui montre ce produit ou mène à sa page. Sans pub active : écartée, comptée dans « écartés », pas de fiche, pas de ligne dans le tableau.
- **Plus de 3 pubs qui respectent ses critères** (choix de l'utilisateur, 03/12/2026 : « s'il y a des ads actifs et s'il y a plus de 3 ads qui respectent les critères ») : en plus d'une pub active, la boutique doit avoir **plus de 3 pubs (donc au moins 4) pour ce produit qui respectent ses critères**. Ses critères (les mêmes que dans ses skills « analyse-produit » et « recherche-trendtrack-manuel ») :
  - **Critère 1 (vues / dépense)**, pour chaque pub : soit **400 000 vues (impressions) ou plus** (pub active ou arrêtée), soit **60 à 70 €/jour ou plus** (le seuil qu'il donne) **avec au moins 5 jours de diffusion**.
  - **Critère 2 (moment)**, à noter sans écarter : le produit a explosé ces 2 derniers mois, ou à la même période les années d'avant (produit saisonnier).
  - Moins de 4 pubs qui passent : écartée (« moins de 4 pubs qui respectent tes critères »). Comment vérifier : étape 3, « Test critères ».
- **Les nouveaux comptent autant que les gros** : chercher à chaque fois ceux qui ont lancé le produit ou leur 1re pub **aujourd'hui ou hier** (filet D), et les marquer 🆕. Ils ne peuvent pas encore avoir 5 jours de pub : ils vont dans une liste à part, **« 🆕 à surveiller »** (pas comptés comme concurrents confirmés), et la vérification de chaque jour les fait passer dans la liste quand ils respectent les critères.
- Français, tutoiement, simple et court. Liens en clair, jamais entre backticks.
- **Toujours les liens** (demande de l'utilisateur, 03/12/2026 : « envoie-moi les liens, comment tu veux que je sache ? ») : pour chaque boutique citée, dans la conversation comme dans le tableau, le lien de la page produit et le lien de **toutes ses pubs actives** dans la bibliothèque Meta : `https://www.facebook.com/ads/library/?active_status=active&ad_type=all&country=ALL&view_all_page_id=<id de la page>` (l'id de la page est dans chaque résultat de `ads_library_search`). Boutique pas trouvée : le dire, et donner quand même le lien de ses pubs.
- **Ne jamais inventer un chiffre** : chaque nombre a sa source (Meta, page du site, TrendTrack « estimation »). Pas trouvé = « pas trouvé », jamais « 0 ».
- **Gratuit d'abord** : bibliothèque de pubs Meta, fiches Shopify `.json`, Chrome. TrendTrack (crédits) ensuite, sans dépasser le plafond.
- **Demander avant d'agir** : avant de lancer, annoncer le plan, les pays, le plafond de crédits et le temps, puis attendre son « ok ». Toute action en plus (suivi de marques, tâche automatique, nouveau tableau) : demander d'abord.
- **Même produit seulement** : un produit qui ressemble n'est pas un concurrent direct. Le classer « proche » (autre forme, autre fonction), à part.
- Un produit à la fois. Plusieurs produits envoyés : les faire un par un.

## 0. Départ : une seule question, seulement pour ce qui manque
- **Le produit** : lien de fiche, lien de pub, lien d'une photo, ou nom. Une photo collée dans le chat ne passe pas dans la recherche par image : prendre la photo sur la fiche, ou demander un lien.
- **Pays** : par défaut toute l'Europe (UE + Royaume-Uni + Suisse + Norvège), USA, Canada, Australie (`references/pays.md`).
- **Plafond de crédits TrendTrack** pour ce produit (proposer 100).
- **Où ranger le tableau** : nouvel onglet du « Tableau de Recherche Produit », ou nouveau Google Sheet.
- **Produit déjà dans le tableau** (recherche déjà faite) : proposer le **mode suivi** : seulement le filet D (nouveaux depuis la dernière date du relevé), beaucoup moins de crédits.

Lire la date du jour (`date -u +%F` ; hier : `date -u -d yesterday +%F`), puis `check_credits` (TrendTrack). Annoncer en 3 lignes : plan, crédits prévus (au plus le plafond), temps (voir `JOURNAL.md` pour les durées réelles). Attendre « ok ».
Pas de crédits TrendTrack, ou connecteur absent : tout faire avec Meta et Chrome, et dire ce qui n'a pas pu être vérifié.
Attention : `check_credits` montre les crédits de tout l'espace, pas la part de l'utilisateur. Si le 1er appel répond « API member quota is exhausted », sa part est épuisée : seul le propriétaire de l'espace peut l'augmenter (sinon, attendre le renouvellement). Le dire, et continuer en gratuit (03/12/2026).

## 1. Fiche d'identité du produit (gratuit)
- Fiche Shopify : ajouter `.json` au lien du produit (`…/products/<nom>.json`) : titre, description, prix, variantes (lots), photos. Autre site : lire la page (web-fetch, sinon Chrome).
- Noter : ce que c'est, à quoi ça sert, pour qui, la promesse principale, matière / taille / contenance, prix constaté.
- **Signature du produit** : 3 ou 4 traits qui permettent de dire « c'est le même » (forme, couleur, fonction, accessoire). Elle sert au tri (étape 3).
- **Noms de recherche** : le nom générique et 3 à 5 synonymes en anglais (ce que les gens tapent, ce que disent les pubs), puis leur traduction dans chaque langue des pays visés (`references/pays.md`). Ajouter les noms de marque déjà connus.
- 1 à 3 liens publics de photos (la principale, sur fond neutre si possible).

## 2. Chercher : 5 filets
Tenir une liste de travail : une ligne par boutique (nom, domaine, pays, où elle a été trouvée, date de 1re pub ou de mise en ligne si connue).
**Compter les crédits** : `check_credits` avant et après chaque étape TrendTrack ; s'arrêter au plafond et le dire. Le filet D (nouveaux) passe avant les filets C et E si le plafond est serré. Coûts connus :

| Outil TrendTrack | Coût |
|---|---|
| `search_products`, `product_launch_radar` | 4 par produit renvoyé |
| `search_shops` | 4 par boutique renvoyée (5 avec `include`) |
| `analyze_product` | 4 + 1,5 par pub |
| `get_landing_page` | 2 (+1 avec l'historique) |
| `search_tiktok_library` | 1 par vidéo renvoyée |
| `daily_radar` | 1 par appel |
| `search_shops_by_image`, `search_ads`, `find_similar_shops`, `brief_competitor` | à mesurer, noter dans `JOURNAL.md` |

**A. Par la photo (TrendTrack, le filet le plus efficace)**
- `search_shops_by_image` (image_url, limit 20) : les boutiques qui vendent un produit qui ressemble, plus gros annonceurs d'abord, une ligne par marque (ses autres sites dans `otherStorefronts`).
- Les résultats arrivent par nombre de pubs actives, du plus grand au plus petit : passer à la page suivante (`search_id` + `offset`) tant que les derniers résultats sont encore le même produit **et ont encore des pubs actives**, dans le plafond. Dès qu'une page n'a plus que des boutiques sans pub active, arrêter.
- Peu de résultats : refaire avec une 2e photo (autre angle).

**B. Pubs Meta, langue par langue (gratuit)**
- `ads_library_search` : `ad_active_status` ACTIVE, `search_terms` = un nom de recherche dans la langue, `countries` = tous les pays de cette langue (`references/pays.md`), limit 50. 2 ou 3 noms par langue. Puis les noms anglais sur tous les pays européens : beaucoup de boutiques font leurs pubs en anglais partout.
- Noter pour chaque annonceur : page, lien de la pub, **date de début** (→ jours actifs ; aujourd'hui ou hier = 🆕), pays, **domaine de la page de destination** (pour le test Shopify).
- **Les bons mots** (essai du 03/12/2026) : les phrases longues et génériques (« glow in the dark drawing board ») ne renvoient que du bruit (pubs de romans). Le **nom de marque du produit** (ex. « Glowscape ») et les termes courts de chaque langue (« dessin lumineux », « Leuchtmaltafel », « pizarra luminosa », « lavagna luminosa », « świecąca tablica », « rita med ljus ») marchent. Les résultats arrivent du plus récent au plus ancien, 50 au plus, sans page suivante.
- L'outil ne donne ni le texte, ni l'image, ni le lien de la pub : seulement la page, le titre du lien et la date. Le domaine se trouve à l'étape 3.
- Beaucoup de recherches : les répartir entre 2 agents (anglais + allemand + français + néerlandais ; autres langues), avec les paramètres exacts de l'outil, et leur demander une liste courte par page (environ 9 min chacun).
- **Hors UE (USA, Canada, Australie)** : la bibliothèque y montre moins de choses. Si un pays hors UE ne renvoie rien, vérifier dans Chrome (facebook.com/ads/library, pays + mot-clé) ; sinon écrire « non vérifié ». Jamais « 0 concurrent » sur la seule bibliothèque Meta.
- L'outil répond qu'il faut un compte pub actif : passer par Chrome, ou le dire.

**C. Pubs et produits TrendTrack, pays par pays**
- `search_ads` : query = nom de recherche, `ad_languages` = langue, `country` = pays (US, CA, AU marchent : ça filtre les pays ciblés), `technologies` ["shopify"], status active, limit 20, `max_ads_per_brand` 2 (pour voir plus de boutiques).
- `search_products` (catalogue Shopify) : query = « nom1 / nom2 / nom3 » (au moins un des termes), `selling_countries` = pays visés, `min_active_ads` 1, limit 10 à 20 : ventes estimées sur 30 jours, pubs actives, prix.

**D. Les nouveaux : lancés aujourd'hui ou hier (à faire à chaque fois)**
- `search_ads` : query = noms de recherche (une langue à la fois, l'anglais en premier), `technologies` ["shopify"], `created_after` = hier, `sort_by` newest, status active, limit 20 : les pubs vues pour la 1re fois hier ou aujourd'hui.
- `search_products` : query = « nom1 / nom2 / nom3 », `published_after` = hier, `min_active_ads` 1, `sort_by` newest, limit 10 : produits mis en ligne sur Shopify hier ou aujourd'hui qui ont déjà une pub active.
- `product_launch_radar` : query = « nom1 / nom2 / nom3 », `days` 7, `min_active_ads` 1, `rank_by` newest, limit 10 : lancements des 7 derniers jours qui ont déjà des pubs actives.
- Meta (gratuit) : dans les résultats du filet B, les pubs qui ont commencé aujourd'hui ou hier. Dans Chrome, la bibliothèque Meta permet aussi de filtrer par date.
- Pour chaque boutique trouvée, lire `https://<domaine>/products.json` : la date `published_at` du produit dit quand elle l'a mis en ligne.
- Une boutique qui lance sa 1re pub apparaît en quelques heures dans la bibliothèque Meta, souvent le lendemain dans TrendTrack (délai réel à noter dans `JOURNAL.md`). Pour n'en rater aucune, la vérification chaque jour (étape 8) est le seul moyen.

**E. Les concurrents des concurrents**
- `find_similar_shops` sur les 3 à 5 plus gros concurrents trouvés (limit 10, `sort_by` relevance). Ne garder que ceux qui vendent le même produit (vérifier sur leur site) avec une pub active (test de l'étape 3).
- En option, dans le plafond : `search_tiktok_library` (`has_shop_linked` yes, limit 10).

## 3. Trier et vérifier
- **Trouver le domaine d'une page** (sans TrendTrack) : essayer le nom de la page avec les fins courantes (`.com`, `.shop`, `.store`, `.fr`, `.de`, `.es`, `.it`, `.pl`, `.se`, `.hu`, `.sk`, `.lt`, `try<nom>.com`…) et garder celui dont `/products.json` liste le produit. `https://<domaine>/meta.json` donne aussi, gratuitement, le pays et la monnaie de la boutique. Pas trouvé : « boutique non vérifiée », dans une liste à part (pas dans les concurrents confirmés).
- **Même nom ≠ même produit : toujours regarder la photo.** Exemple du 03/12/2026 : en Europe, « tableau lumineux / pizarra luminosa / LumiBoard » était un tableau LED en plexiglas avec feutres fluo, pas la surface qui brille avec un stylo lumière. Même promesse, autre produit : écarté, mais signalé comme alternative pour le client.
- **Retrouver l'original** : la boutique dont le produit a la date `published_at` la plus ancienne, avec le symbole ™ ou son logo sur les photos, est souvent la marque. Photos de la marque reprises par d'autres (logo changé ou gardé) = risque de plainte : le dire.
- **Test Shopify (gratuit), pour chaque domaine** : `curl -s -m 15 -o /dev/null -w "%{http_code}" "https://<domaine>/products.json?limit=1"` répond 200, ou l'en-tête de la page d'accueil contient `powered-by: Shopify` (`curl -sI https://<domaine>/`). Sans terminal : ouvrir `https://<domaine>/products.json` dans Chrome (une liste de produits en JSON = Shopify). Pas Shopify = retiré, compté dans « écartés ».
- **Test pub active** : au moins une pub active le jour du relevé qui montre ce produit ou mène à sa page. Preuves acceptées : pub trouvée par `ads_library_search` en ACTIVE (ou `page_ids` de sa page Facebook), pub active dans `search_ads`, `min_active_ads` 1 dans `search_products`, ou pubs actives de `get_landing_page` sur sa page produit. Une boutique qui fait de la pub seulement pour d'autres produits ne compte pas. Pas de pub active = écartée.
- **Test critères (plus de 3 pubs qui respectent ses critères)** :
  - **Durée, gratuit** : `ads_library_search` avec `page_ids` = la page Facebook de la boutique, `ad_active_status` ACTIVE, limit 50 : chaque pub a sa date de début (`ad_delivery_start_time`). Compter les pubs de CE produit lancées il y a 5 jours ou plus. Le titre du lien suffit souvent à reconnaître le produit ; page qui vend plusieurs produits avec des titres vagues (« Christmas Sale ») : ouvrir les pubs dans Chrome ou passer par TrendTrack, sinon « non vérifiable ».
  - **Vues et dépense** : publiées par Meta seulement pour les pubs montrées dans l'UE (et en partie au Royaume-Uni). Lire « Reveal EU Spend » carte par carte dans la bibliothèque Meta avec Chrome (gratuit), ou les estimations TrendTrack (`get_landing_page`, `scan_ad`, en crédits, à étiqueter « estimation »). Pubs vues seulement aux USA, au Canada ou en Australie : ces chiffres n'existent nulle part.
  - **Verdict** : ✅ au moins 4 pubs qui passent, chiffres lus ; 🟡 au moins 4 pubs actives de 5 jours ou plus, mais vues et dépense non publiées ou non lues (gardée, avec « dépense à confirmer ») ; ⏳ à surveiller (pubs trop récentes, ex. une marque qui vient de relancer toutes ses pubs : date où elles auront 5 jours) ; ❌ moins de 4 pubs qui passent (écartée) ; ❔ non vérifiable (dire pourquoi).
  - « Plus de 3 » = au moins 4. S'il donne un autre seuil (nombre de pubs, €/jour, vues), prendre le sien.
- Garder une boutique seulement si sa page montre le même produit (signature de l'étape 1). Sinon : « proche », ou retirer.
- Fusionner les doublons : une marque avec plusieurs boutiques ou pays = une seule ligne, avec la liste des pays.
- Type : **marque** (fabrique le produit, son logo dessus) ou **revendeur / dropshipper**.

## 4. Fiche de chaque concurrent
Pour tous : nom, boutique (lien), pays de la boutique, pays où il vend ou fait de la pub, type, même produit ou proche, **lancé le** (mise en ligne du produit ou 1re pub), 🆕 si aujourd'hui ou hier.
Pour les 15 à 20 plus gros (pubs actives, trafic, ventes) **et pour tous les 🆕**, en plus :
- **Prix et offre** : `<domaine>/products/<nom>.json` (gratuit) : prix dans sa devise et en € (taux du jour, source notée), lots, promo, cadeau, livraison, garantie.
- **Pubs** : nombre de pubs actives (Meta), plus ancienne pub active depuis (jours), nouvelles pubs ces 14 derniers jours (oui / non), lien de la meilleure pub.
- **Accroche** : la promesse et le format de sa meilleure pub (face caméra, avant/après, démonstration…), en une ligne.
- **Taille** : ventes estimées sur 30 jours et trafic mensuel (TrendTrack, « estimation », en $). Portée et dépense UE : `get_landing_page` sur sa page produit, seulement pour les 3 à 5 plus gros.
- **Avis** : note et nombre d'avis (sur sa boutique, Trustpilot).
- `brief_competitor` (résumé complet d'une boutique) : seulement sur les 2 ou 3 plus gros, si le plafond le permet.

## 5. Lecture pays par pays
Pour chaque pays (ou groupe de pays de même langue) :
- nombre de boutiques concurrentes (toutes ont des pubs actives), le plus gros, depuis quand, nombre de 🆕 ;
- statut : 🟢 **libre** (aucune boutique avec pub active trouvée), 🟠 **possible** (1 à 3), 🔴 **saturé** (plus de 3 qui font de la pub depuis des semaines), ⚪ **non vérifié**. Hors UE, la dépense n'est pas publiée : statut jugé sur le nombre d'annonceurs et leur ancienneté, et le dire. Plusieurs 🆕 dans un pays = il commence à se remplir : le signaler ;
- prix du marché : le plus bas, le médian, le plus haut (en €).

Puis : les 3 à 5 accroches qui reviennent chez les plus gros (à adapter, jamais à copier mot pour mot, et pas de reprise de leurs vidéos telles quelles), et les risques vus (marque déposée, seul vendeur = la marque elle-même, promesse santé refusée par Meta, produit saisonnier…).
Le statut se fonde sur des signaux, pas sur une garantie de ventes : le dire ainsi.

## 6. Tableau Google Sheet
- Lire d'abord le tableau et son en-tête ; ne jamais écraser une ligne ; pas de doublon (même domaine = même ligne).
- Un onglet par produit, « Concurrents – <produit> », plus un bloc « Pays ». Colonnes : `references/tableau.md`.
- Mode suivi : ajouter seulement les nouvelles boutiques, marquées 🆕 avec la date du relevé.
- Sans connecteur Google Sheets, ou tableau introuvable dans le Drive branché (il peut être sur un autre compte Google de l'utilisateur) : fichier .xlsx envoyé dans la conversation, et proposer de partager le tableau avec le compte branché ou d'en créer un nouveau.

## 7. Rendu dans la conversation (court)
```
**[Produit]** : N boutiques Shopify avec plus de 3 pubs qui respectent tes critères (X même produit, Y proches) dans Z pays, + K 🆕 à surveiller

**Le produit** : ce que c'est, promesse, prix constaté

**🆕 À surveiller (lancées aujourd'hui ou hier, ou pubs trop récentes)**
- Nom (lien) : pays, prix X €, 1re pub le JJ/MM (ou produit mis en ligne le JJ/MM), accroche « … »

**Carte des pays**
🔴 saturé : …
🟠 possible : …
🟢 libre : …
⚪ non vérifié : …

**Les 5 plus gros**
1. Nom : boutique (lien), toutes ses pubs (lien Meta), pays, prix X €, N pubs actives dont M de 5 jours ou plus, ✅/🟡 critères, ventes ≈ X $/mois (estimation TrendTrack), accroche « … »
…

**Prix du marché** : de X € à Y € (médian Z €)
**Accroches qui reviennent** : …
**Risques** : …
**Pas vérifié** : …  · **Écartés** : N pas Shopify, M sans pub active, P moins de 4 pubs qui respectent tes critères
**Tableau** : lien
**Crédits TrendTrack utilisés** : N (plafond P)
```

## 8. Après
- Proposer, sans le faire : **une vérification chaque jour** (tâche automatique qui relance le mode suivi sur ce produit et n'envoie que les nouvelles boutiques), et/ou suivre les plus gros dans TrendTrack (brandtracker ; `daily_radar` donne alors leurs nouvelles pubs et nouveaux produits pour 1 crédit par jour) ; récupérer leurs meilleures vidéos pour les traduire.
- Si le dépôt `mes-videos-amine-ia` est ouvert : ajouter une entrée dans `.claude/skills/concurrents-monde/JOURNAL.md` (date, produit, pays, crédits réels par étape, durée, délai d'apparition des nouveaux dans TrendTrack, ce qui a marché ou bloqué). Si une étape a mal marché, améliorer ce skill. Enregistrer directement sur `main`, puis le dire en une ligne.
