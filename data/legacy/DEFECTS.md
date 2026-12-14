# Injected defects (generated)

Seed `42`. Re-running the generator with the same seed reproduces these files byte-for-byte in content.

The pipeline's catch rate is measured against this list (`output/catch_rate.md`).

| # | File | Excel row | Field | Defect | Detail |
|---|---|---|---|---|---|
| 1 | customers_old.xlsx | 234 | N° TVA | `duplicate_vat` | C0233 duplicates C0026 (same VAT, different spelling) |
| 2 | customers_old.xlsx | 235 | N° TVA | `duplicate_vat` | C0234 duplicates C0142 (same VAT, different spelling) |
| 3 | customers_old.xlsx | 236 | N° TVA | `duplicate_vat` | C0235 duplicates C0208 (same VAT, different spelling) |
| 4 | customers_old.xlsx | 237 | N° TVA | `duplicate_vat` | C0236 duplicates C0014 (same VAT, different spelling) |
| 5 | customers_old.xlsx | 238 | N° TVA | `duplicate_vat` | C0237 duplicates C0084 (same VAT, different spelling) |
| 6 | customers_old.xlsx | 239 | Nom | `fuzzy_duplicate` | C0238 looks like C0210 (no VAT, same name+postcode) |
| 7 | customers_old.xlsx | 240 | Nom | `fuzzy_duplicate` | C0239 looks like C0168 (no VAT, same name+postcode) |
| 8 | customers_old.xlsx | 20 | N° TVA | `invalid_vat_checksum` | C0019: BE1126474863 |
| 9 | customers_old.xlsx | 53 | N° TVA | `invalid_vat_checksum` | C0052: BE0895170049 |
| 10 | customers_old.xlsx | 128 | N° TVA | `invalid_vat_checksum` | C0127: BE0879437342 |
| 11 | customers_old.xlsx | 32 | N° TVA | `missing_vat` | C0031 |
| 12 | customers_old.xlsx | 119 | N° TVA | `missing_vat` | C0118 |
| 13 | customers_old.xlsx | 23 | N° TVA | `missing_vat` | C0022 |
| 14 | customers_old.xlsx | 127 | N° TVA | `missing_vat` | C0126 |
| 15 | customers_old.xlsx | 224 | N° TVA | `missing_vat` | C0223 |
| 16 | customers_old.xlsx | 232 | Nom | `missing_mandatory` | C0231 |
| 17 | suppliers_old.xlsx | 12 | N° TVA | `duplicate_vat` | S011 duplicates S001 |
| 18 | suppliers_old.xlsx | 13 | Devise | `invalid_currency` | S012: 'KSH?' |
| 19 | products_old.xlsx | 100 | Réf | `missing_reference` | Tamper 58 mm |
| 20 | products_old.xlsx | 106 | Réf | `same_ref_different_name` | RC-12-1KG appears twice with different names |
| 21 | products_old.xlsx | 46 | TVA | `invalid_tax_rate` | RC-09-1KG: 19% |
| 22 | products_old.xlsx | 66 | TVA | `invalid_tax_rate` | RC-14-1KG: 7% |
| 23 | products_old.xlsx | 101 | Unité | `unknown_uom` | ACC-006: 'palette?' |
| 24 | products_old.xlsx | 73 | Prix vente | `ambiguous_decimal` | CAP-01-50: '1,234' (1.234 or 1234?) |
| 25 | inventory_2026.xlsx | 46 | Quantité | `negative_stock` | RC-11-1KM: -12 |
| 26 | inventory_2026.xlsx | 20 | Lot | `missing_lot` | GC-009 is lot-tracked but has no lot |
| 27 | inventory_2026.xlsx | 81 | Réf | `unknown_product` | GC-999 not in product master |
| 28 | open_invoices.xlsx | 52 | Code tiers | `missing_partner` | F2026-1199 → C9999 does not exist |
| 29 | open_invoices.xlsx | 53 | Taux TVA | `invalid_tax_rate` | F2026-1200: 9% does not exist in Belgium |
| 30 | open_invoices.xlsx | 54 | TTC | `total_mismatch` | F2026-1201: 420 + 25.20 ≠ 455.20 |

## Noise that is cleaned, not rejected

- VAT numbers in mixed formats (`BE 0123.456.789`, `0123456789`, `be0123456789`)
- Units written as `kg`, `KG`, `kilo`, `Kg`, `1000 g`, `pce`, `u`, `unit`
- Amounts as numbers, `1.234,50` (Belgian) and `1,234.50` (English)
- Dates as `31/12/2026`, `2026-12-31`, `31-12-26`, `31.12.2026` and real Excel dates
- Leading/trailing spaces and lower/upper case in names and cities
- Payment terms in free text (`30 j fin de mois`, `30 days`, `Comptant`)
