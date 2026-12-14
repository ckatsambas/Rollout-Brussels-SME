# D2 · Fit-Gap Analysis

**Client:** Torréfaction Bruxelloise SRL (fictional) · **Odoo:** 19.0 Community (Env A) / Odoo Online trial (Env B) · **Version:** 1.0, 13 Dec 2026

**Method.** Each requirement from D1 was checked against **standard Odoo first**, in the actual 19.0 Community source and database, not from memory. A requirement only becomes customisation when standard + configuration cannot meet it **and** the business case is clear.

Legend: **Fit** = standard, works as is · **Config** = standard after configuration · **Gap** = needs code · **Edition** = where it was verified.

| ID | Requirement | Standard Odoo | Configuration | Customisation | Edition | Decision and evidence |
|---|---|---|---|---|---|---|
| R-01 | B2B quotations and segment pricelists | Yes | Pricelists Horeca −8 %, Bureaux −4 % (≥ 20); quotation template | No | Community | Config. T-001 PASS |
| R-02 | Reserve stock; backorder when short | Yes | — | No | Community | Fit. T-002, N-003 PASS |
| R-03 | Replenishment: MO for finished goods, PO for green coffee | Yes | Reordering rules (min/max) + BoMs + vendor prices | No | Community | Config. In 19.0 Buy/Manufacture are warehouse routes; the rule's route is inferred from BoM/vendor or set on the rule. T-003 PASS |
| R-04 | Approval of purchases > EUR 5,000 | Yes | Purchase › Purchase Order Approval, two steps, EUR 5,000 | No | Community | Config (verified: `po_double_validation` in 19.0 Community `purchase`) |
| R-05 | Lots on green and roasted coffee; lot on delivery slip and invoice | Yes | Lots & serial numbers; lot on delivery slip; lot on invoice | No | Community | Config. T-004, T-011 PASS |
| R-06a | Trace delivery → finished lot → MO → green lot | Yes | Lot tracking on components and finished goods | No | Community | Fit: standard traceability already links the lots |
| R-06b | Capture roast loss | Partially | BoM: green kg = finished kg ÷ 0.84; actual consumption entered on the MO | No | Community | Config: loss = extra consumption. **By-product/scrap rejected**: roast loss is water and chaff, not a stock item |
| R-06c | Yield vs expected, batch cost, cost impact; report by batch/roaster/supplier | **No** | — | **Yes — `roast_batch`** | Community | **Only gap built.** Standard has no per-roast yield KPI, no expected-yield comparison and no cost impact |
| R-07 | Block a roast MO without green lot | No | — | Yes (same module, 1 rule) | Community | Part of `roast_batch`. N-007 PASS |
| R-08 | Belgian CoA, 6 %/21 % VAT, fiscal positions | Yes | `l10n_be` (be_comp); taxes 6 % goods / 21 %; Domestic / Intra-Community / EU B2C / Extra-Community auto-applied | No | Community | Fit. T-006 PASS |
| R-09 | Peppol BIS 3.0 send/receive | Yes | EAS 0208 + endpoint; registration; customers on Peppol sending | No | **Community (free)** | Config. T-007 PASS **in demo mode = simulated**; test mode on the Docker install |
| R-10 | CODA bank statement import | Yes (Enterprise) | Accounting › Bank import | No | **Enterprise** | `l10n_be_coda` is **not** in the 19.0 Community source tree (checked). Options: Env B (Enterprise) or OCA `account_statement_import_coda` (19.0 branch exists). Decision: validate in **Env B**; mention OCA as a Community alternative to the client |
| R-11 | VAT return / Intervat | Yes (Enterprise) | Belgian tax report | No | **Enterprise** | Env B only. T-012 |
| R-12 | Legacy data migration | Partially (CSV/XLSX import) | — | **Yes — migration pipeline** | Both | Odoo's import tool cannot de-duplicate on normalised VAT, check Belgian check digits, reject ambiguous decimals, or reconcile. Pipeline built (Python, external-ID upsert) |
| R-13 | Roles and access | Yes | 4 users with least-privilege groups | No | Community | Config |
| R-14 | French user guide | n/a | — | — | — | D6 |

## The one decision I chose *not* to customise

**Roast loss as a by-product.** A first idea was to model the 16 % weight loss as a by-product "roast loss" on the BoM so it would be visible in stock moves. Rejected: the loss is moisture and chaff that never exists as stock, the by-product would need a fake zero-cost product and scrap location, and it would distort inventory valuation. Standard Odoo already does the right thing when the BoM consumes 1.19 kg green per 1 kg roasted and the roaster records the **actual** green weight. The only thing standard lacks is the **comparison** (yield vs expected, cost impact), so that is all `roast_batch` adds: one model, one validation, one report.

## Summary

| Classification | Requirements |
|---|---:|
| Fit (standard as is) | 3 (R-02, R-06a, R-08) |
| Config (standard + configuration) | 7 (R-01, R-03, R-04, R-05, R-06b, R-09, R-13) |
| Gap built (customisation) | 3 requirements, 2 customisations: `roast_batch` (R-06c, R-07) and the migration pipeline (R-12) |
| Enterprise-only, validated in Env B | 2 (R-10 CODA, R-11 VAT return) |
| Deliverable, not a system feature | 1 (R-14 user guide) |

Customisation footprint: one small Community module (≈ 190 lines of Python logic; ≈ 500 lines with views, report and tests) and the migration scripts, which are used once at cut-over and are not part of the running system.
