# Environments: what was validated where

**Rule:** Community is the permanent implementation environment. Enterprise is a separately documented validation environment. Enterprise work is never presented as part of the Community installation.

| | Environment A — Community (permanent) | Environment B — Enterprise (temporary trial) |
|---|---|---|
| Odoo version | **19.0 Community** (`server_version` 19.0, branch `19.0` of github.com/odoo/odoo, Dec 2026) | *To record on day 1 of the trial* (Odoo Online runs a SaaS release, likely newer than 19.0) |
| Hosting | Local Docker (`docker-compose.yml`: odoo:19.0 + postgres:16). The evidence in this repo was produced on the same 19.0 code base run from source with PostgreSQL 16 | Odoo Online trial |
| Database | `golive`, built by `scripts/build_env_a.sh` + `scripts/run_all.sh` | Same seed: `config/configure.py` + `migration/pipeline.py` against the trial URL (`environment: B` in `config.yaml`) |
| Apps | Sales, Purchase, Inventory, Manufacturing, Invoicing (`account`), `l10n_be`, `account_peppol`, `roast_batch` | + Accounting (`account_accountant`), Belgian reports (`l10n_be_reports`), CODA (`l10n_be_coda`) |
| Peppol | **Demo mode** (simulated; no internet in the build workspace) → to repeat in **test mode** on Docker | Not needed (validated in A) |
| Tests | T-001…T-011 except T-008, N-001…N-007 | T-008 (CODA), T-012 (VAT return / Intervat) |
| Evidence | `output/`, `evidence/env_A/` | `evidence/env_B/` (screenshots + recording, labelled "Enterprise trial") |
| Status | ✅ Built and tested 13 Dec 2026 | ⏳ Week 4 (trial will expire: everything recorded during the window) |

## Edition checks done in the actual code base (19.0)

| Feature | Where checked | Result |
|---|---|---|
| Peppol send/receive | `addons/account_peppol` present in Community 19.0; installed and registered (demo) | **Community** |
| Peppol demo vs test mode | `account_peppol/tools/demo_utils.py` mocks all proxy calls when `account_peppol.edi.mode = demo` | Demo results are **simulated**; only test mode counts as a test-network exchange |
| CODA import | No `l10n_be_coda` in `addons/` of 19.0 Community | **Enterprise** (or OCA `account_statement_import_coda`, branch 19.0 exists on github.com/OCA/l10n-belgium) |
| Belgian VAT report / Intervat export | Not in Community `l10n_be` | **Enterprise** (`l10n_be_reports`) — to confirm in Env B |
| Purchase approval threshold | `purchase/models/res_config_settings.py`: `po_order_approval`, `po_double_validation_amount` | **Community**, standard setting |
| Buy / Manufacture routes | `product_selectable = False` in 19.0 data; reordering rule route inferred from BoM / vendor | Set the route on the reordering rule, not on the product |
| XML-RPC external API | `/xmlrpc/2` works in 19.0 (JSON-2 API is the newer alternative) | Used by the pipeline; one file (`odoo_client.py`) to switch later |

## Open questions from the brief — answered

| Question | Answer | Source |
|---|---|---|
| Belgian e-invoicing exclusions, B2C | Mandatory for B2B between Belgian VAT-registered businesses since 1 Jan 2026 (tolerance on fines until end of March 2026). Not mandatory: B2C, bankrupt taxpayers, taxpayers making only Art. 44 exempt supplies, flat-rate scheme, taxpayers not established in Belgium; cross-border B2B out of scope | efacture.belgium.be; Wolters Kluwer BE; hub.brussels |
| CODA in Community 19.0 | No (see table above) | Odoo 19.0 source tree |
| Belgian accounting reports Enterprise-only | Tax report export/Intervat = Enterprise (to confirm in B) | Odoo docs, Belgium localization |
| Online trial version vs Community | To record on trial day 1 | — |
| Belgian VAT check digits | 97 − (first 8 digits mod 97) = last 2 digits; 10 digits starting 0 or 1 | python-stdnum `stdnum.be.vat`; Austrian BMF UID construction rules |
| VAT rate for roasted coffee | 6 % (Royal Decree no. 20, Table A covers coffee, including roasted or decaffeinated) | SPF Finances VAT rates; myfid.be summary of AR 20 |
| Purchase approval threshold standard? | Yes, Purchase › Settings › Purchase Order Approval (two steps, minimum amount) | Odoo 19.0 source |

## Sources

- Job ad (Sander, Business Analyst Odoo): https://www.wearesander.com/en/jobs/business-analyst-odoo/90829
- Odoo docs — Belgium fiscal localization: https://www.odoo.com/documentation/18.0/applications/finance/fiscal_localizations/belgium.html
- Odoo docs — Electronic invoicing / Peppol: https://www.odoo.com/documentation/18.0/applications/finance/accounting/customer_invoices/electronic_invoicing.html
- Odoo source 19.0: https://github.com/odoo/odoo/tree/19.0
- OCA l10n-belgium (CODA for Community): https://github.com/OCA/l10n-belgium
- Belgian e-invoicing exceptions: https://www.wolterskluwer.com/fr-be/expert-insights/exceptions-to-mandatory-e-invoicing
- E-invoicing guide (hub.brussels): https://info.hub.brussels/en/guide/insurance-taxation-accounting/e-invoicing-your-key-questions-answered-2026
- Tolerance period: https://blog.degandpartners.com/fr/article/facturation-electronique-tolerance-annoncee/29336
- SPF Finances — VAT rates: https://finance.belgium.be/en/enterprises/vat/vat-obligation/rates-and-calculation/vat-rates
- Coffee at 6 % (AR n° 20 summary): https://www.myfid.be/ressources/comptabilite/taux-tva/
- Belgian VAT check digits (python-stdnum): https://sources.debian.org/src/python-stdnum/2.1-3/stdnum/be/vat.py
