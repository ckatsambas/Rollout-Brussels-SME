# Go-Live Brussels (P-06): an end-to-end Odoo 19 implementation for a Belgian SME

Fictional client **Torréfaction Bruxelloise SRL**, a Brussels coffee roaster and B2B wholesaler, moves from Excel, PDF invoices and an old accounting package to **Odoo 19.0 Community**. This repo holds the analysis, the configuration (applied by script), the data migration, the one custom module, the tests and the go-live plan. Every result comes from a real run.

**Portal:** open `site/index.html`. **Demo video:** *(add the link after week 5)*

| | Result (Environment A, Odoo 19.0 Community) |
|---|---|
| UAT | 17 passed · 0 failed · 2 need Enterprise (CODA, VAT return) — `docs/D4_…` |
| Migration | 30/30 injected defects caught · re-run creates 0 records · stock value reconciles 100 % · receivables gap explained to the cent |
| Module `roast_batch` | 6/6 Odoo tests · blocks a roast MO with no green lot · yield, loss, cost impact per roast |
| Rule tests | 53 pytest tests |
| Peppol | BIS Billing 3.0 UBL generated with EAS 0208 — **demo mode, exchange simulated** |

## What's where

```
docs/          D1 BRD (FR) · D2 fit-gap · D3 FDD + configuration log · D4 tests + UAT report · D5 go-live · D6 user guide (FR)
               environments.md (Community vs Enterprise, sources) · process_maps/ (Mermaid) · pdf/ (printable)
config/        configure.py — configuration as code (base + manufacturing), writes docs/config_log.csv
migration/     generate_legacy_data.py · pipeline.py · rules.py · odoo_client.py · mapping.yaml · tests/
addons/        roast_batch/ — custom module + TransactionCase tests
uat/           run_uat.py (end-to-end flow + test plan) · capture_evidence.py (screenshots, UBL export)
data/legacy/   generated messy Excel files + DEFECTS.md
output/        logs, rejected.csv, duplicates.csv, reconciliation (cutover_*), uat_results, test logs
evidence/      env_A/ screenshots and the Peppol UBL file · env_B/ (Enterprise trial, week 4)
site/          the project portal (static)
scripts/       build_env_a.sh · run_all.sh · build_docs.py · build_site_data.py · build_pdfs.py
```

## Build Environment A (Docker, Windows/macOS/Linux)

```bash
docker compose up -d db
docker compose run --rm odoo odoo -d golive -i base --stop-after-init --without-demo=True --db_host=db --db_user=odoo --db_password=odoo
docker compose run --rm -T odoo odoo shell -d golive --db_host=db --db_user=odoo --db_password=odoo < scripts/bootstrap_db.py
docker compose run --rm odoo odoo -d golive -i contacts,sale_management,purchase,stock,mrp,account,l10n_be,account_peppol,purchase_stock,sale_stock,mrp_account,stock_account,roast_batch --stop-after-init --db_host=db --db_user=odoo --db_password=odoo
docker compose up -d
```

Then, with Python 3.11+ (`pip install pandas openpyxl pyyaml rapidfuzz python-stdnum pytest playwright`):

```bash
cp migration/config.example.yaml migration/config.yaml
export ODOO_PASSWORD=admin           # PowerShell: $env:ODOO_PASSWORD="admin"  — never committed
scripts/run_all.sh                   # configure → legacy files → dry run → migrate ×2 → BoMs/rules → UAT → evidence
python scripts/build_docs.py && python scripts/build_site_data.py
```

Module tests: `odoo -d rbtest -i roast_batch --test-tags /roast_batch --stop-after-init`. Rule tests: `pytest migration/tests -q`.

**Peppol test mode (to do on the Docker install, needs internet):** before registering, set system parameter `account_peppol.edi.mode = test`, register the company (EAS 0208, endpoint 0477472701 is fictional — use a test identifier), send an invoice, record the result as T-007 *test mode*.

## Honesty rules followed

- Community is the permanent environment; Enterprise-only items are tested separately and labelled (`docs/environments.md`).
- Demo-mode Peppol is reported as **simulated**.
- No invented results: D3, D4 and the portal are generated from `output/` by scripts.
- Client, people, VAT numbers and amounts are fictional.
