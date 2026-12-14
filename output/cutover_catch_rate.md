# Defect catch rate

**30 / 30 injected defects caught (100%).** Consequential rejections (row depends on a rejected parent record): 2. Issues raised on rows with no injected defect: 0.

| File | Row | Injected defect | Caught by |
|---|---:|---|---|
| customers_old.xlsx | 234 | `duplicate_vat` | ✅ duplicate_vat (merge) |
| customers_old.xlsx | 235 | `duplicate_vat` | ✅ duplicate_vat (merge) |
| customers_old.xlsx | 236 | `duplicate_vat` | ✅ duplicate_vat (merge) |
| customers_old.xlsx | 237 | `duplicate_vat` | ✅ duplicate_vat (merge) |
| customers_old.xlsx | 238 | `duplicate_vat` | ✅ duplicate_vat (merge) |
| customers_old.xlsx | 239 | `fuzzy_duplicate` | ✅ duplicate_fuzzy (merge) |
| customers_old.xlsx | 240 | `fuzzy_duplicate` | ✅ duplicate_fuzzy (merge) |
| customers_old.xlsx | 20 | `invalid_vat_checksum` | ✅ vat_checksum (reject) |
| customers_old.xlsx | 53 | `invalid_vat_checksum` | ✅ vat_checksum (reject) |
| customers_old.xlsx | 128 | `invalid_vat_checksum` | ✅ vat_checksum (reject) |
| customers_old.xlsx | 32 | `missing_vat` | ✅ vat_missing (flag) |
| customers_old.xlsx | 119 | `missing_vat` | ✅ vat_missing (flag) |
| customers_old.xlsx | 23 | `missing_vat` | ✅ vat_missing (flag) |
| customers_old.xlsx | 127 | `missing_vat` | ✅ vat_missing (flag) |
| customers_old.xlsx | 224 | `missing_vat` | ✅ vat_missing (flag) |
| customers_old.xlsx | 232 | `missing_mandatory` | ✅ name_missing (reject) |
| suppliers_old.xlsx | 12 | `duplicate_vat` | ✅ duplicate_vat (merge) |
| suppliers_old.xlsx | 13 | `invalid_currency` | ✅ currency_invalid (reject) |
| products_old.xlsx | 100 | `missing_reference` | ✅ ref_missing (reject) |
| products_old.xlsx | 106 | `same_ref_different_name` | ✅ ref_duplicate (reject) |
| products_old.xlsx | 46 | `invalid_tax_rate` | ✅ tax_rate_not_be (reject) |
| products_old.xlsx | 66 | `invalid_tax_rate` | ✅ tax_rate_not_be (reject) |
| products_old.xlsx | 101 | `unknown_uom` | ✅ uom_unknown (reject) |
| products_old.xlsx | 73 | `ambiguous_decimal` | ✅ amount_ambiguous (reject) |
| inventory_2026.xlsx | 46 | `negative_stock` | ✅ stock_negative (reject) |
| inventory_2026.xlsx | 20 | `missing_lot` | ✅ lot_missing (reject) |
| inventory_2026.xlsx | 81 | `unknown_product` | ✅ product_unknown (reject) |
| open_invoices.xlsx | 52 | `missing_partner` | ✅ partner_missing (reject) |
| open_invoices.xlsx | 53 | `invalid_tax_rate` | ✅ tax_rate_not_be (reject) |
| open_invoices.xlsx | 54 | `total_mismatch` | ✅ total_mismatch (reject) |

## Consequential rejections

These rows are fine themselves but point to a record that was rejected; they import automatically once the parent is fixed.

| File | Row | Key | Rule |
|---|---:|---|---|
| inventory_2026.xlsx | 41 | RC-09-1KG/RB-26-833 | product_rejected |
| inventory_2026.xlsx | 58 | CAP-01-50/ | product_rejected |
