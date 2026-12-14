# D6 · Guide utilisateur Odoo — Torréfaction Bruxelloise

*Version 1.0 · Odoo 19 · à garder près du poste de travail. Un écran = une tâche. Les captures se trouvent dans `evidence/env_A/`.*

*Note : le module spécifique (lot de torréfaction) affiche ses libellés en anglais (« Roast batch ») ; la traduction française est prévue en hypercare.*

---

## 1. Ventes — créer et confirmer une commande (Sophie)

1. **Ventes › Commandes › Nouveau.**
2. **Client** : tapez le nom. La **liste de prix** se remplit seule (Horeca ou Bureaux) — ne la changez pas.
3. **Modèle de devis** : *Offre B2B standard*.
4. **Ajouter un produit** : ex. *Espresso Blend 1 kg grains*, quantité.
5. **Envoyer** le devis par e-mail ; quand le client accepte : **Confirmer**.
6. Si le stock manque, Odoo prévoit la torréfaction et l'achat tout seul. Vous n'avez rien à faire.

> ✅ Vérifiez : le prix net = prix catalogue − remise du client (8 % Horeca).

## 2. Entrepôt — réceptionner du café vert (Karim)

1. **Inventaire › Réceptions** › ouvrez la réception du fournisseur.
2. Sur la ligne café vert, cliquez sur **≡ (détails)** et saisissez le **numéro de lot** écrit sur le sac (ex. `GL-27-001-01`) et les **kg**.
3. Emplacement : **WH/Stock/Café vert**.
4. **Valider.**

> ⚠️ Sans lot, la réception ne peut pas être validée. Pas de lot sur le sac ? Créez-en un : `GL-AA-ORIGINE-NN`.

## 3. Torréfaction — ordre de fabrication et lot de torréfaction (Lucas)

1. **Fabrication › Ordres de fabrication** › ouvrez l'OF (créé automatiquement).
2. **Vérifier la disponibilité.** Notez le lot de café vert proposé.
3. Indiquez la **quantité produite** et le **lot produit** (ex. `RB-27-001`).
4. Pesez le café vert réellement chargé : corrigez la **quantité consommée** sur la ligne café vert.
5. Cliquez sur **Roast batch** (bouton en haut). Tout est prérempli : lot vert, fournisseur, kg entrés, kg sortis, torréfacteur. **Corrigez les poids si la balance dit autre chose**, puis **Enregistrer**.
6. Revenez à l'OF : **Produire tout / Marquer comme fait.**

> ⛔ Si vous oubliez l'étape 5, Odoo bloque avec le message *« cannot be marked as done: roasted coffee needs a roast batch with its green coffee lot »*. C'est normal : faites l'étape 5.

**Lire le résultat :** *Yield* = rendement (ex. 83,2 %), *Roast loss* = perte (16,8 %), *Yield vs expected* = écart (−0,8 pt) et *Cost impact* (ex. 9,96 €) = l'argent perdu par rapport au rendement prévu de 84 %.

## 4. Entrepôt — livrer (Karim)

1. **Inventaire › Livraisons** › ouvrez la livraison.
2. Le lot de café torréfié est déjà choisi. **Valider.**
3. Stock insuffisant ? Odoo propose un **reliquat** : choisissez **Créer un reliquat**, le reste partira plus tard.

## 5. Comptabilité — facturer et envoyer via Peppol (Nathalie)

1. Depuis la commande : **Créer une facture › Facture normale › Créer**.
2. Vérifiez : TVA **6 %** sur le café (21 % sur les accessoires), position fiscale **Domestic** pour un client belge.
3. **Confirmer**, puis **Envoyer** : la case **Peppol** est cochée pour les clients belges assujettis. **Envoyer.**
4. Onglet *Autres infos* / statut Peppol : *En cours* puis *Terminé*.

> ⚠️ Client sans numéro de TVA ou non joignable sur Peppol : Odoo propose l'e-mail. Signalez-le à l'administrateur.

## 6. Comptabilité — paiements et relevés (Nathalie)

- **Relevé CODA** (Enterprise) : **Comptabilité › Tableau de bord › Banque › Importer** le fichier `.cod` de la banque, puis lettrez.
- **Sans CODA** : sur la facture, **Enregistrer un paiement** › journal Banque › **Créer le paiement**. Statut : **Payé**.

## 7. Retrouver un lot (rappel produit)

1. **Inventaire › Produits › Lots/Numéros de série** › cherchez le lot livré (ex. `RB-27-001`).
2. **Fabrication › Roast batches** › cherchez *Finished lot* = ce lot → vous voyez le **lot de café vert** et le **fournisseur**.
3. Pour la liste des clients livrés : sur le lot, bouton **Traçabilité**.

## 8. Formation (plan court)

| Session | Public | Durée | Exercice |
|---|---|---|---|
| 1 | Ventes | 45 min | Devis Horeca de 100 kg, confirmation, envoi |
| 2 | Entrepôt | 60 min | Réception avec lot, livraison avec reliquat |
| 3 | Torréfaction | 60 min | OF + lot de torréfaction, lecture du rendement |
| 4 | Comptabilité | 90 min | Facture Peppol, paiement, rapprochement, clôture TVA |
| 5 | Tous | 30 min | Le flux complet en démo (vidéo de 3 min) + questions |

Chaque participant refait l'exercice seul dans la base de test et signe la feuille de présence. Questions : la boîte partagée support (voir D5).
