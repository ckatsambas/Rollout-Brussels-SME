# D4 · Test & UAT plan and UAT report

**Client:** Torréfaction Bruxelloise SRL (fictional) · **Environment A:** Odoo 19.0 Community, database `golive` · **Version:** 1.0, 13 Dec 2026

## 1. Approach

- **Unit level.** `pytest migration/tests` — 53 passed in 0.06s (cleaning and validation rules).
  `roast_batch` — Odoo `TransactionCase` tests: 6/6 passed (0 failed, 0 errors) (`output/module_tests.log`).
- **Migration level.** 30 defects are injected on purpose into the legacy files (`data/legacy/DEFECTS.md`); the pipeline must catch them.
- **End-to-end / UAT.** `uat/run_uat.py` plays the business transaction of the brief through the real Odoo API and checks every expected result. Each test records ID, scenario, steps, expected, actual, pass/fail, evidence, issue, resolution, environment and Odoo version. Nothing in the results table is typed by hand.
- **Environment B** (Enterprise trial) tests are listed with status **NOT RUN** until the trial window (week 4).

## 2. Results at a glance

| | Count |
|---|---:|
| Passed | **17** |
| Failed | **0** |
| Not run (need Environment B) | **2** |
| Injected migration defects caught | **30/30** |

## 3. Positive tests
| ID | Scenario | Expected | Actual (from the run) | Result | Env | Evidence |
|---|---|---|---|---|---|---|
| T-001 | Create B2B sales quotation | Customer's pricelist Horeca; unit price = list 26.00 - 8% = 23.92 | S00001: pricelist 'Horeca (cafés, restaurants) (EUR)', net unit 23.92, untaxed 2392.00, VAT 143.52 | **PASS** | A | sale.order S00001 · `evidence/env_A/T-001_sales_order.png` |
| T-002 | Confirm sales order | Delivery created; available finished stock (0) reserved, rest waiting | WH/OUT/00001 state 'confirmed', reserved 0 of 100 | **PASS** | A | stock.picking WH/OUT/00001 |
| T-003 | Shortage triggers replenishment | MO for the finished blend, then an RFQ for green coffee to the main supplier | MO WH/MO/00001 for 140 units (origin OP/00001 - S00001); RFQ P00001 707 kg to Green Beans Antwerp NV at 7.40/kg; forecast green after MO -106.6 kg | **PASS** | A | mrp.production WH/MO/00001; purchase.order P00001 · `evidence/env_A/T-003_purchase_order.png` |
| T-004 | Confirm and receive purchase order | Receipt done; green coffee lot recorded in WH/Stock/Café vert | P00001 'purchase'; WH/IN/00001 'done'; lot GL-27-001-01 707.0 kg in WH/Stock/Café vert | **PASS** | A | purchase.order P00001; stock.picking WH/IN/00001; stock.lot GL-27-001-01 · `evidence/env_A/T-004_receipt_with_lot.png` |
| T-005 | Complete manufacturing order | Finished lot in stock; roast batch with green lot, supplier, yield, loss and cost | MO 'done'; RB/2026/0001: lot GL-27-001-01 from Green Beans Antwerp NV, 168.270 kg in / 140.000 kg out, yield 83.2% (expected 84%), cost 1245.20, impact 9.96 EUR; finished on hand 140 | **PASS** | A | roast.batch RB/2026/0001; stock.lot RB-27-001 · `evidence/env_A/T-005_roast_yield_pivot.png` |
| T-006 | Validate customer invoice | 6% Belgian VAT on coffee; fiscal position Domestic; amounts consistent | INV/2026/00041 posted: untaxed 2392.00 + VAT 143.52 = 2535.52; taxes ['6%']; fiscal position 'Domestic' | **PASS** | A | account.move INV/2026/00041 · `evidence/env_A/T-006_customer_invoice.png` |
| T-007 | Send structured invoice via Peppol | Demo mode: exchange completes and is labelled SIMULATED (test mode = real test-network exchange, not available in this workspace) | SIMULATED exchange: Peppol state 'done', message demo_a05d849e-ec20-4059-943a-ee9a38347c0f, UBL BIS 3 XML attached: True | **PASS** | A | account.move INV/2026/00041 (Peppol tab) · `evidence/env_A/T-007_peppol_ubl_bis3.xml` |
| T-008 | Import CODA file | Bank transactions imported | Not run in Environment A: Belgian CODA import (l10n_be_coda) is not in Odoo 19.0 Community (checked in the source tree). Run in Environment B (Enterprise trial) or with the OCA module account_statement_import_coda (branch 19.0 exists). | **NOT RUN** | B |  |
| T-009 | Reconcile payment | Invoice status = paid | payment_state 'paid', residual 0.00 | **PASS** | A | account.move INV/2026/00041 |
| T-010 | Re-run migration | No duplicate records created (idempotency) and no live stock overwritten | created 0; record counts before = after ({'res.partner': 245, 'product.template': 100, 'stock.lot': 54, 'account.move': 54}); products whose stock changed: 0 | **PASS** | A | output/import_summary.md, output/runs/ |
| T-011 | Trace a delivered lot back | Full chain visible | Delivery done: WH/OUT/00001 lot RB-27-001 (100) -> WH/MO/00001 -> RB/2026/0001 -> green lot GL-27-001-01 -> Green Beans Antwerp NV | **PASS** | A | roast.batch, stock.lot traceability · `evidence/env_A/T-011_delivery_lots.png` |
| T-012 | Produce Belgian VAT return | Report generated / exported | Not run in Environment A: Belgian tax report export is Enterprise (Accounting reports). To run in Environment B. | **NOT RUN** | B |  |

## 4. Negative tests

| ID | Scenario | Expected | Actual (from the run) | Result | Evidence |
|---|---|---|---|---|---|
| N-001 | Import customer with invalid VAT number | Rejected and listed in rejected.csv | 3 rejected: C0019 BE1126474863, C0052 BE0895170049, C0127 BE0879437342 | **PASS** | output/rejected.csv |
| N-002 | Import invoice for missing customer/supplier | Rejected (referential integrity) | 1 rejected: F2026-1199 -> C9999 (partner_missing) | **PASS** | output/rejected.csv |
| N-003 | Confirm delivery with insufficient stock | Blocked / backorder | Validation opened 'stock.backorder.confirmation'; shipped available qty (done); backorder WH/OUT/00003 'confirmed' for the rest | **PASS** | stock.picking WH/OUT/00002 / WH/OUT/00003 |
| N-004 | Product with unknown unit of measure | Rejected | 1 rejected: ACC-006 'palette?' | **PASS** | output/rejected.csv |
| N-005 | Invoice with invalid tax rate | Rejected | 1 rejected: F2026-1200 9% | **PASS** | output/rejected.csv |
| N-006 | Duplicate migration record | Merged or flagged, not duplicated | 8 merged (6 exact VAT, 2 fuzzy); T-010 re-run created 0 records | **PASS** | output/duplicates.csv |
| N-007 | Complete roast MO without green coffee lot | Blocked by roast_batch validation | Blocked: "WH/MO/00001 cannot be marked as done: roasted coffee needs a roast batch with its green coffee lot."; MO state 'progress' | **PASS** | mrp.production WH/MO/00001 |

## 5. Issue log

| # | Found in | Issue | Resolution | Status |
|---|---|---|---|---|
| I-01 | T-010, first UAT run | Re-running the migration after the flow reset 4 live stock quants to the opening count (and would have reset AVCO costs) | Opening stock loaded once per quant; `--reload-stock` (pre-go-live only) and `--no-update` (post-go-live) flags; T-010 now also checks that no stock changed | Closed, re-tested PASS |
| I-02 | Pipeline unit tests | `N.V.` was not normalised like `NV`, weakening fuzzy duplicate detection for suppliers | `name_key()` strips dots before removing legal forms; test added | Closed |
| I-03 | First import attempt | Odoo rejected generated NL/CH VAT numbers (checksum) that the pipeline had accepted on format only | Pipeline now validates EU and Swiss VAT with python-stdnum, the same library Odoo uses | Closed |
| I-04 | T-007 | Peppol only in **demo mode** here (no internet in the build workspace) | Repeat in **test mode** on the Docker install (`account_peppol.edi.mode = test` before registration) | Open — week 2/4 |
| I-05 | T-008, T-012 | CODA import and VAT return are Enterprise-only in 19.0 | Run in Environment B during the trial; OCA CODA module noted as Community alternative | Open — week 4 |
| I-06 | Reconciliation | Suspense 499000 shows 2,075.20 EUR = 3 legacy receivables rejected by the rules; stock TB − Odoo = 4,285.09 EUR explained by rejected stock rows (+ one bag never booked) | Client fixes the source rows; re-run imports only those records | Open — client action before cut-over |

## 6. UAT report (one page)

**Scope:** the end-to-end transaction of the brief plus 7 negative tests, Environment A, Odoo 19.0 Community.

**Run:** 17 tests executed, **17 passed, 0 failed**; 2 Enterprise tests pending Environment B.

**What the flow proved:** S00001 for 100 × Espresso Blend 1 kg grains to Brasserie Toone (Horeca price) → reordering created WH/MO/00001 (140 units) and P00001 → green lot GL-27-001-01 received → RB/2026/0001 roasted 168.27 kg into 140 kg, yield 83.2 % vs 84 % expected, cost impact 9.96 EUR → delivered lot RB-27-001 → INV/2026/00041 with 6 % VAT sent as Peppol BIS Billing 3.0 (**simulated**, demo mode) → paid → traced back: WH/OUT/00001 lot RB-27-001 (100) -> WH/MO/00001 -> RB/2026/0001 -> green lot GL-27-001-01 -> Green Beans Antwerp NV.

**Open issues:** I-04 (Peppol test mode), I-05 (Enterprise tests), I-06 (client data fixes). None blocks the business flow.

**Recommendation:** **GO for configuration sign-off and user training**; final go/no-go for production after I-04/I-05 are closed in week 4 and the client has fixed the rejected rows (I-06). See D5 for the go/no-go checklist.
