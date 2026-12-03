# Tableau Google Sheet

Un onglet par produit : « Concurrents – <produit> ». Lire l'en-tête existant avant d'écrire ; ne jamais écraser une ligne ; pas de doublon (même site = même ligne).

## Bloc 1 : une ligne par concurrent
| Colonne | Contenu |
|---|---|
| Concurrent | nom de la boutique ou de la marque |
| Site | lien de la page du produit |
| Type | marque / revendeur / marketplace |
| Même produit ? | oui / proche |
| Pays de la boutique | code ISO |
| Pays de vente ou de pub | codes ISO, séparés par des virgules |
| Prix (devise) | ex. 39,90 USD |
| Prix (€) | au taux du jour |
| Offre | lots, promo, cadeau, livraison, garantie |
| Pubs actives | nombre + source (Meta / TrendTrack) |
| Plus ancienne pub active | date (JJ/MM/AAAA) |
| Nouvelles pubs 14 j | oui / non |
| Meilleure pub | lien |
| Accroche | promesse + format, une ligne |
| Ventes 30 j (estimation) | en $, source TrendTrack |
| Trafic mensuel (estimation) | visites, source TrendTrack |
| Avis | note / nombre (Trustpilot, Amazon) |
| Trouvé par | photo / Meta / TrendTrack / Amazon / web |
| Date du relevé | JJ/MM/AAAA |
| Remarques | risques, doutes, ce qui n'a pas pu être vérifié |

Une case sans donnée : « pas trouvé » ou « non vérifié », jamais 0.

## Bloc 2 : une ligne par pays (sous le bloc 1, ou onglet « Pays – <produit> »)
| Pays | Statut (🟢 libre / 🟠 possible / 🔴 saturé / ⚪ non vérifié) | Concurrents actifs | Le plus gros | Prix médian (€) | Remarque |
