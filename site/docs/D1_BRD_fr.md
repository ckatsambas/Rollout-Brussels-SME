# D1 · Document des exigences métier (BRD)

**Client :** Torréfaction Bruxelloise SRL *(client fictif)* · **Projet :** mise en place d'Odoo 19 · **Version :** 1.0 · **Date :** 13/12/2026
**Auteur :** Christos Katsampas, analyste fonctionnel · **Statut :** validé pour la configuration

---

## 1. Contexte et objectifs

Torréfaction Bruxelloise est un torréfacteur bruxellois (~25 personnes) qui achète du café vert, le torréfie, l'emballe et le vend surtout à des cafés, restaurants et bureaux belges (B2B), avec un petit webshop B2C. Aujourd'hui, clients, stock et prix vivent dans Excel ; la comptabilité est dans un ancien logiciel ; les factures partent en PDF par e-mail.

**Déclencheur :** depuis le 1er janvier 2026, la facture électronique structurée est obligatoire pour les opérations B2B entre assujettis TVA établis en Belgique. Le SPF Finances a toléré les manquements pendant le 1er trimestre 2026 ; cette tolérance est terminée. À cela s'ajoutent des ruptures de stock, l'absence de traçabilité des lots et un coût de revient estimé « au jugé ».

**Objectifs mesurables**

| # | Objectif | Indicateur de réussite |
|---|---|---|
| O1 | Factures B2B conformes | 100 % des factures B2B belges envoyées via Peppol (BIS Billing 3.0) |
| O2 | Stock fiable | Écart inventaire < 1 % en valeur au 1er comptage après démarrage |
| O3 | Traçabilité alimentaire | Remonter d'une livraison au lot de café vert et au fournisseur en < 2 minutes |
| O4 | Coût réel de la torréfaction | Rendement et perte de chaque torréfaction mesurés ; écart de coût vs rendement attendu |
| O5 | Rapprochement bancaire | Relevés importés et paiements lettrés sans ressaisie |

## 2. Douleurs actuelles (as-is)

1. **Factures PDF** : les clients B2B demandent des factures structurées via Peppol.
2. **Stock faux dans Excel** : le café vert manque sans prévenir ; les achats se font dans l'urgence.
3. **Aucune traçabilité** lot de café vert → torréfaction → livraison (risque en cas de rappel).
4. **Perte à la torréfaction non mesurée** (le café perd ~16 % de son poids) : le coût produit est deviné.
5. **Rapprochement bancaire manuel** à partir des relevés papier/PDF.

```mermaid
flowchart LR
  A[Commande client<br/>e-mail / téléphone] --> B[Excel : prix + stock]
  B --> C{Stock ?}
  C -- non --> D[Appel au fournisseur<br/>dans l'urgence]
  C -- oui --> E[Torréfaction<br/>poids non noté]
  D --> E --> F[Livraison<br/>sans lot]
  F --> G[Facture Word/PDF<br/>par e-mail]
  G --> H[Saisie manuelle<br/>dans la compta]
  H --> I[Relevé bancaire<br/>pointé à la main]
```

## 3. Processus cible (to-be) dans Odoo

```mermaid
flowchart LR
  A[Devis B2B<br/>liste de prix Horeca/Bureaux] --> B[Commande confirmée<br/>stock réservé]
  B -- manque --> C[Règle de réapprovisionnement<br/>→ ordre de fabrication]
  C -- café vert manquant --> D[Demande de prix<br/>→ bon de commande]
  D --> E[Réception<br/>lot de café vert saisi]
  E --> F[Torréfaction<br/>lot de torréfaction : rendement, perte, coût]
  F --> G[Livraison<br/>lot imprimé sur le BL]
  G --> H[Facture TVA 6 %<br/>envoyée via Peppol]
  H --> I[Relevé CODA importé<br/>paiement lettré]
```

## 4. Périmètre

**Dans le périmètre :** Ventes, Achats, Inventaire (lots, emplacements, règles de réapprovisionnement), Fabrication (torréfaction et conditionnement), Facturation/Comptabilité belge (plan comptable, TVA, positions fiscales, Peppol), import CODA, reprise des données Excel, module spécifique « Lot de torréfaction », formation et démarrage.

**Hors périmètre (phase 2) :** webshop Odoo, paie, CRM avancé, application mobile de livraison, comptabilité analytique, e-reporting (à suivre : le Conseil des ministres du 18/07/2026 a lancé l'obligation de rapportage électronique des données de facturation).

### Périmètre réglementaire e-facturation (vérifié sur sources publiques)

| Flux | Traitement retenu |
|---|---|
| Ventes B2B à des assujettis TVA belges | Facture structurée via **Peppol BIS Billing 3.0** (obligatoire) |
| Achats auprès de fournisseurs belges | Réception des factures fournisseurs via Peppol |
| Ventes B2C (webshop) | Hors obligation B2B ; facture/ticket classique |
| Achats/ventes UE et hors UE | Hors obligation (opérations transfrontalières) ; Peppol seulement si la contrepartie est joignable |

Exceptions de la loi (pour information, ne concernent pas le client) : assujettis en faillite, opérations exemptées par l'article 44 du Code TVA, régime forfaitaire, assujettis non établis en Belgique.

**Identification Peppol :** schéma EAS `0208` (numéro d'entreprise belge), point de terminaison = numéro d'entreprise.

**TVA applicable :** le café, même torréfié, relève du taux réduit de **6 %** (AR n° 20, tableau A) ; les accessoires (tasses, moulins…) du taux normal de **21 %**.

## 5. Exigences

| ID | Exigence | Priorité | Processus |
|---|---|---|---|
| R-01 | Devis et commandes B2B avec liste de prix selon le segment (Horeca −8 %, Bureaux −4 % dès 20 unités) | Must | Ventes |
| R-02 | Réservation du stock à la confirmation ; reliquat si stock insuffisant | Must | Ventes/Stock |
| R-03 | Réapprovisionnement automatique : fabrication du produit fini, achat du café vert | Must | Stock/Achats/Fabrication |
| R-04 | Approbation du propriétaire pour les achats > 5 000 € | Should | Achats |
| R-05 | Lots obligatoires sur café vert et café torréfié ; lot sur le bon de livraison et la facture | Must | Stock |
| R-06 | Saisie de chaque torréfaction : lot vert, fournisseur, kg entrés/sortis, rendement, perte, coût, écart vs attendu | Must | Fabrication |
| R-07 | Interdire de clôturer une torréfaction sans lot de café vert | Must | Fabrication |
| R-08 | Plan comptable belge, TVA 6 %/21 %, positions fiscales national/intra-UE/extra-UE | Must | Comptabilité |
| R-09 | Envoi et réception des factures via Peppol (BIS 3.0) | Must | Comptabilité |
| R-10 | Import des relevés CODA et lettrage des paiements | Must | Comptabilité |
| R-11 | Déclaration TVA périodique (Intervat) | Must | Comptabilité |
| R-12 | Reprise : clients, fournisseurs, articles, stock d'ouverture par lot, factures ouvertes, balance d'ouverture — avec rapport de rejets et rapprochement | Must | Reprise |
| R-13 | Rôles : ventes, entrepôt, torréfaction, comptabilité, administrateur | Must | Sécurité |
| R-14 | Guide utilisateur en français et formation par rôle | Must | Conduite du changement |

## 6. Hypothèses et contraintes

- Odoo **19.0 Community** est l'environnement d'implémentation permanent (Docker). Les fonctions comptables belges réservées à **Enterprise** (import CODA, déclaration TVA/Intervat) sont validées dans un essai Odoo Online séparé et documentées comme telles (voir `environments.md`).
- Un seul entrepôt (Anderlecht), un torréfacteur de 25 kg, une ligne de conditionnement.
- Date de bascule : 31/12/2026 ; gel des données legacy 2 jours ouvrables avant.
- Toutes les données du client sont fictives.

## 7. Critères d'acceptation globaux

Le flux de bout en bout (devis → paiement) passe sans contournement ; tous les tests positifs et négatifs du plan D4 sont « réussis » ou ont une cause d'édition documentée ; la reprise se rapproche en nombre d'enregistrements, en valeur de stock et en balance (D4, `output/reconciliation.md`).

**Sources :** loi du 6 février 2024 et FAQ efacture.belgium.be ; SPF Finances, taux de TVA ; documentation Odoo, localisation belge et facturation électronique. Liens complets dans `environments.md`.
