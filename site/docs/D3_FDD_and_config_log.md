# D3 · Functional Design Document and configuration log

**Client:** Torréfaction Bruxelloise SRL (fictional) · **Odoo:** 19.0 Community (Environment A) · **Version:** 1.0, 13 Dec 2026

This document turns each requirement (D1) into a configuration decision (D2 says *why* it is standard, configuration or code).
The configuration is applied **as code** by `config/configure.py`; section 5 is generated from what that script actually applied,
so the log cannot drift from the system.

## 1. Solution overview

| Area | Design |
|---|---|
| Apps | Sales, Purchase, Inventory, Manufacturing, Invoicing/Accounting (`l10n_be`), Peppol (`account_peppol`), custom `roast_batch` |
| Company | Torréfaction Bruxelloise SRL, BE0477472701, EUR, fiscal year = calendar year, Belgian chart `be_comp` |
| Warehouse | WH (Anderlecht), 1-step receipt and delivery; internal locations Café vert / Emballage / Produits finis |
| Products | 5 categories (green coffee, roasted coffee, capsules, packaging, accessories), AVCO, periodic valuation |
| Units | kg, g, Units, *Boîte* (capsules), *Sac 60 kg* (green coffee) |
| Supply | Reordering rules min/max. Finished goods → Manufacture; green coffee and packaging → Buy (vendor prices with lead times from the legacy file) |
| Manufacturing | 1 BoM per roasted SKU: green kg = finished kg ÷ 0.84 + bag + label + valve; routing Roast (T1) → Pack (PACK) |
| Accounting | Taxes 6 % (coffee) / 21 % (accessories), fiscal positions auto-applied, Peppol EAS 0208, migration suspense 499000 |
| Custom | `roast_batch`: roast batch per MO with green lot, supplier, kg in/out, yield, loss, cost, cost impact; MO cannot close without it |

## 2. Process design (to-be) and the Odoo object at each step

| Step | Who | Odoo | Key setting |
|---|---|---|---|
| Quote and order | Sales | Sales order | Pricelist from customer segment, template *Offre B2B standard* |
| Reserve / short | System | Delivery order | Reserve on confirmation; backorder for the rest |
| Make | System → Roaster | Manufacturing order | Reordering rule RC-01-1KG min 10 / max 40, route Manufacture |
| Buy | System → Owner | RFQ → PO | Reordering rule GC-001 min 300 / max 600, route Buy, vendor lead time; approval > EUR 5,000 |
| Receive | Warehouse | Receipt | Lot mandatory on green coffee (e.g. GL-27-001-01) |
| Roast | Roaster | MO + **Roast batch** | Prefilled from consumed moves; actual green weight entered; MO blocked without green lot |
| Deliver | Warehouse | Delivery | Finished lot printed on the delivery slip |
| Invoice | Accounting | Customer invoice | 6 % VAT, fiscal position Domestic, lot on invoice, Send via Peppol |
| Get paid | Accounting | Bank statement / payment | CODA import (Env B) or payment registration (Env A) |

## 3. Custom module `roast_batch` (functional spec handed to the developer)

**Business need.** For every roast: which green lot and supplier went in, how much weight was lost, what the batch really cost; compare to expected yield; trace any delivery back to its green lot.

**Fields.** batch number (RB/YYYY/NNNN), MO, roasted product, finished lot, green lot, green product, supplier (from the lot's receipt, editable), roaster, roast date, kg in, kg out, expected yield % (from product, default 84), yield %, loss %, yield vs expected (points), green cost/kg, batch cost, cost impact.

**Formulas.** yield = out ÷ in × 100; loss = 100 − yield; batch cost = in × green cost/kg; **cost impact = (expected − actual yield) ÷ 100 × kg in × green cost/kg** (positive = money lost).
Brief example: 100 kg in, 84 out, expected 85 % → yield 84 %, loss 16 %, impact = 1 kg × cost. Unit test `test_01` checks exactly this.

**Rules.** (1) A roasted product's MO cannot be marked done without a batch that names its green lot. (2) Out cannot exceed in. (3) Quantities ≥ 0.

**Acceptance criteria.** AC1 batch prefilled from the MO (lot with the largest consumption, kg actually consumed, kg produced × product weight, roaster from the work order). AC2 supplier comes from the green lot's receipt. AC3 MO blocked without batch (N-007). AC4 list/pivot/graph by supplier, roaster, green product; PDF report. AC5 access: production users read/write/create; managers also delete.

**Build.** Model `roast.batch` (+ mail tracking), extensions of `mrp.production` (smart button, *Roast batch* header button, mark-done check in `_button_mark_done_sanity_checks`), `product.template` (roasted flag, expected yield), `stock.lot` (reverse links). `TransactionCase` tests: **6/6 passed (0 failed, 0 errors)**.

**Known simplifications.** One *main* green lot per batch (the largest); all consumed lots remain on the MO moves. Blends are modelled from one base origin; real post-roast blending would add a blending BoM level. One MO can exceed the 25 kg roaster load: in production, MOs would be split per roast (max quantity on the reordering rule or *Split* on the MO).

## 4. Migration design (summary — details in `migration/` and D4)

Extract → clean → validate → map → import (XML-RPC, external IDs `migration.*`) → reconcile. Open items go in at their incl.-VAT amount against suspense **499000** with no tax (VAT already declared in the legacy system); the opening entry sends 400000/440000 to 499000 too, so 499000 must net to zero. Opening stock is loaded **once** (issue I-01); `--reload-stock` before go-live, `--no-update` after.

Cut-over run results: customers 239 source rows → 228 imported (4 rejected, 7 merged); products 100/106; stock lines 75/80; open items 50/53.

## 5. Configuration log (generated from `docs/config_log.csv`)

Environment A · Odoo 19.0 · applied by `config/configure.py` · 41 settings.

| # | Phase | Area | Setting | Value | Reason |
|---|---|---|---|---|---|
| 1 | base | Company | Legal name / form | Torréfaction Bruxelloise SRL | Fictional SRL/BV client; Belgian company |
| 2 | base | Company | VAT / enterprise number | BE0477472701 / 0477472701 | Passes the mod-97 check; used as Peppol endpoint (fictional client) |
| 3 | base | Company | Fiscal localization | Belgium (be_comp chart) | Belgian PCMN chart, taxes, tax report and fiscal positions come from l10n_be |
| 4 | base | Company | Fiscal year | 1 Jan - 31 Dec | Calendar year, matches the legacy package |
| 5 | base | Company | Currency | EUR | Belgian company; CHF supplier handled as foreign currency |
| 6 | base | Inventory | Lots & serial numbers | On | Food-safety traceability green lot -> roast -> delivery (pain 3) |
| 7 | base | Inventory | Storage locations | On | Separate green coffee, packaging and finished goods locations |
| 8 | base | Inventory | Units of measure | On | kg, g, unit, box and 60 kg bag are all used |
| 9 | base | Inventory | Lot on delivery slip / invoice | On | Customer sees the lot for recalls |
| 10 | base | Sales | Pricelists | On | Café/horeca vs office prices (pain: prices kept in Excel) |
| 11 | base | Sales | Quotation templates | On | Standard B2B offer |
| 12 | base | Sales | Line discounts | On | Occasional commercial gestures |
| 13 | base | Purchase | Purchase order approval | Two steps above EUR 5,000 | Owner approves large green-coffee contracts; standard Community setting (verified in 19.0 source) |
| 14 | base | Manufacturing | Work orders | On | Roaster and packing line as work centres; needed for roast batch machine |
| 15 | base | Inventory | UoM 'Sac 60 kg' | 60 x kg | Green coffee is bought in 60 kg jute bags |
| 16 | base | Inventory | UoM 'Boîte' | 1 x Units | Capsules are sold per box |
| 17 | base | Accounting | Payment term '30 jours fin de mois' | created | Common legacy term not in the default list |
| 18 | base | Accounting | Payment term '60 jours' | created | Two suppliers invoice at 60 days |
| 19 | base | Inventory | Product categories | Café vert, Café torréfié, Capsules, Emballage, Accessoires | Mirror the legacy categories; drive accounts, routes and reports |
| 20 | base | Inventory | Costing method | Average cost (AVCO), periodic valuation | Green coffee prices move per contract; AVCO smooths them. Perpetual valuation left off for go-live (accountant's choice) |
| 21 | base | Inventory | Locations | WH/Stock/Café vert, Emballage, Produits finis | Matches the physical layout; stock counted per zone |
| 22 | base | Sales | Pricelist 'Horeca' | -8% on roasted coffee | Café/restaurant segment price (legacy 'Tarif = cafe') |
| 23 | base | Sales | Pricelist 'Bureaux' | -4% on roasted coffee from 20 units | Office segment price (legacy 'Tarif = office') |
| 24 | base | Sales | Quotation template | Offre B2B standard (30 days validity) | One standard offer for cafés and offices |
| 25 | base | Manufacturing | Work centre T1 | 25 kg roaster, EUR 45/h, 10 min warm-up/cool-down | Single roaster; cost per hour from the owner |
| 26 | base | Manufacturing | Work centre PACK | Packing line, EUR 32/h | Bagging, labelling, valve |
| 27 | base | Users | Roles | admin, sales, warehouse, production, accountant | Least privilege per job; fictional people |
| 28 | base | Accounting | Peppol EAS / endpoint | 0208 / 0477472701 | Belgian enterprise number scheme (EAS 0208) |
| 29 | base | Accounting | Peppol mode | demo (state: receiver) | Workspace has no internet: results are a SIMULATED exchange. Test mode must be set before registration on the Docker install |
| 30 | base | Accounting | Fiscal positions | Domestic / Intra-Community / EU B2C / Extra-Community (auto-apply) | Shipped by l10n_be; auto-applied by country and VAT |
| 31 | base | Accounting | Sales taxes used | 6% (goods, coffee) and 21% (accessories) | Coffee incl. roasted is in the 6% table (KB/AR 20 Table A); accessories standard 21% |
| 32 | base | Accounting | Migration suspense account | 499000 Suspense Accounts | Open items and opening balance pass through 499000, which must net to 0 |
| 33 | manufacturing | Manufacturing | Bills of materials | 58 BoMs: green kg = finished kg / 0.84 + bag + label + valve | Expected yield 84% (16% roast loss). Roast loss is captured as extra green consumption (standard), not as a by-product |
| 34 | manufacturing | Manufacturing | Routing | Torréfaction (T1, 0.6 min/kg) -> Conditionnement (PACK) | Gives work-centre cost and the roaster on the roast batch |
| 35 | manufacturing | Manufacturing | Blend modelling | Each blend roasted from one base origin | Simplification for the demo; real post-roast blending would add a blending BoM level |
| 36 | manufacturing | Purchase | Vendor pricelists | 34 supplier prices with lead times | Lead times taken from the legacy supplier file (e.g. '6 semaines' -> 42 days) |
| 37 | manufacturing | Inventory | Reordering rule RC-01-1KG | min 10 / max 40, route Manufacture | Manufacture finished Espresso Blend when forecast < 10 |
| 38 | manufacturing | Inventory | Reordering rule GC-001 | min 300 / max 600, route Buy | Safety stock = ~3 weeks of Brazil (lead time 21 days) |
| 39 | manufacturing | Inventory | Reordering rule PK-002 | min 200 / max 1000, route Buy | Bags |
| 40 | manufacturing | Inventory | Reordering rule PK-004 | min 200 / max 1000, route Buy | Labels |
| 41 | manufacturing | Inventory | Reordering rule PK-007 | min 300 / max 2000, route Buy | Valves |

Screenshots of the resulting screens: `evidence/env_A/` (CFG_*, T-*).
