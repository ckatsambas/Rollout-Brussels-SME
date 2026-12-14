# Reconciliation report

Run: 2026-12-13 18:13 · Odoo 19.0 · database `golive` · environment A

## 1. Record counts

| Entity | Source rows | Rejected | Merged duplicates | Expected in Odoo | In Odoo (external IDs) | Check |
|---|---:|---:|---:|---:|---:|---|
| customers | 239 | 4 | 7 | 228 | 228 | ✅ |
| suppliers | 12 | 1 | 1 | 10 | 10 | ✅ |
| products | 106 | 6 | 0 | 100 | 100 | ✅ |
| inventory | 80 | 5 | 0 | 75 | 75 | ✅ |
| open_invoices | 53 | 3 | 0 | 50 | 50 | ✅ |
| opening_balances | 13 | 0 | 0 | 1 entry | 1 | ✅ |

_Inventory rows are aggregated per product/location/lot before import, so 'expected' can be lower than source minus rejected._

## 2. Opening stock

| Measure | Legacy (cleaned) | Odoo | Difference |
|---|---:|---:|---:|
| Products with stock | 64 | 64 | 0 |
| Total quantity (mixed units) | 26,407.000 | 26,407.000 | 0.000 |
| Stock value (qty × cost), EUR | 119,850.48 | 119,850.48 | -0.00 |
| Trial balance 300000 + 330000, EUR | 124,135.57 | – | -4,285.09 vs Odoo |

Lines with a quantity difference: **0**.
Inventory value reconciled (Odoo vs cleaned legacy): **100.00%**.

SQL on the staging layer: `SELECT ROUND(SUM(value),2), ROUND(SUM(qty),3) FROM clean_inventory` → 119,850.48 EUR, 26,407.000.

Rejected stock rows (in the warehouse count, not in Odoo):

| Row | Product / lot | Rule | Value EUR |
|---:|---|---|---:|
| 20 | GC-009/ | lot_missing | 869.40 |
| 41 | RC-09-1KG/RB-26-833 | product_rejected | 157.05 |
| 46 | RC-11-1KM/RB-26-556 | stock_negative | 0.00 |
| 58 | CAP-01-50/ | product_rejected | 3,258.64 |
| 81 | GC-999/GL-26-999-01 | product_unknown | 480.00 |

Trial balance minus Odoo = **4,285.09 EUR**; rejected rows = **4,765.09 EUR**.
The rejected rows explain the gap except 480.00 EUR, which is exactly row 81 (GC-999/GL-26-999-01, product_unknown): stock that was counted but never booked in the ledger. Gap explained ✅; action: ask the warehouse what this bag is.

## 3. Open items vs trial balance

| Ledger | Cleaned legacy items | Odoo (posted) | Trial balance | Odoo − TB | Explained by rejected items |
|---|---:|---:|---:|---:|---:|
| Receivables 400000 | 52,579.07 (40) | 52,579.07 (40) | 54,654.27 | -2,075.20 | -2,075.20 |
| Payables 440000 | 33,982.96 | 33,982.96 (10) | 33,982.96 | 0.00 | 0.00 |

## 4. Opening balance

| Check | Result |
|---|---|
| Legacy trial balance debits = credits | 286,039.99 = 286,039.99 ✅ |
| Opening entry in Odoo | MISC/2026/12/0001 · posted · 286,039.99 EUR |
| Suspense 499000 balance after open items + opening entry | 2,075.20 EUR ⚠️ must be explained |

The suspense balance equals the receivables in the legacy ledger whose open items were rejected (2,075.20 EUR): matches ✅. Fix those invoices in the source file and re-run: the pipeline will add only them.

## 5. Verdict

All record counts match. 19 records rejected, 8 duplicates merged, 7 records imported with a flag. Rejected records are listed with the rule and a suggested fix in `rejected.csv`.
