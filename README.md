# Rollout-Brussels-SME

**An end-to-end Odoo 19 implementation for a Belgian SME.**

A fictional client, **Torréfaction Bruxelloise SRL** — a Brussels coffee roaster and B2B wholesaler of about 25 people — moves from Excel, PDF invoices and an old accounting package to **Odoo 19.0 Community**. This repository holds the whole rollout: requirements, fit-gap, configuration applied as code, the data migration, the one custom module, the tests and the go-live plan. Every result comes from a real run against an Odoo database.

**Project site:** [ckatsambas.github.io/Rollout-Brussels-SME](https://ckatsambas.github.io/Rollout-Brussels-SME/) (source in `site/`)  
**Author:** Christos Katsampas

## Results

| | Environment A · Odoo 19.0 Community |
|---|---|
| Acceptance tests | **17 passed · 0 failed** · 2 need Enterprise (CODA import, VAT return) |
| Data migration | **30 / 30** planted defects caught · a second run creates **0** records · opening stock reconciles **100 %** · receivables gap explained to the cent |
| Custom module `roast_batch` | **6 / 6** Odoo tests · a roast cannot close without its green-coffee lot · yield, loss and cost impact per roast |
| Migration rules | **53** unit tests |
| Peppol | Peppol BIS Billing 3.0 UBL generated with EAS 0208 — **exchange simulated (demo mode)** |

## The business case

The client had to start sending structured e-invoices to Belgian B2B customers (mandatory since 1 January 2026), and the same move had to fix stock kept in Excel, the missing traceability from green-coffee lot to delivery, roasting loss that was never measured, and bank reconciliation done by hand.

The approach was **standard first**: every requirement was checked against Odoo 19.0 itself — in the source and in the database — and classified as standard, configuration, custom or Enterprise-only before anything was built. Only two customisations were justified: the `roast_batch` module and the migration pipeline.

## Repository

```
docs/          D1 business requirements (FR) · D2 fit-gap · D3 functional design + configuration log
               D4 test plan + UAT report · D5 go-live and support plan · D6 user guide (FR)
               environments.md (Community vs Enterprise, sources) · process_maps/ · pdf/
config/        configure.py — configuration as code; writes docs/config_log.csv
migration/     generate_legacy_data.py · pipeline.py · rules.py · odoo_client.py · mapping.yaml · tests/
addons/        roast_batch/ — custom module with its tests
uat/           run_uat.py (end-to-end transaction and test plan) · capture_evidence.py
data/legacy/   the generated legacy Excel files and DEFECTS.md (the planted defects)
output/        logs, rejected.csv, duplicates.csv, reconciliation, UAT results, test logs, every import run
evidence/      env_A/ Odoo screenshots and the Peppol UBL file · env_B/ Enterprise trial
site/          the project site (static HTML, CSS, JS)
scripts/       build_env_a.sh · run_all.sh · build_docs.py · build_site_data.py · build_pdfs.py
```

## Run it yourself

**1. Build Environment A** (Docker, any OS):

```bash
docker compose up -d db
docker compose run --rm odoo odoo -d golive -i base --stop-after-init --without-demo=True --db_host=db --db_user=odoo --db_password=odoo
docker compose run --rm -T odoo odoo shell -d golive --db_host=db --db_user=odoo --db_password=odoo < scripts/bootstrap_db.py
docker compose run --rm odoo odoo -d golive -i contacts,sale_management,purchase,stock,mrp,account,l10n_be,account_peppol,purchase_stock,sale_stock,mrp_account,stock_account,roast_batch --stop-after-init --db_host=db --db_user=odoo --db_password=odoo
docker compose up -d
```

**2. Configure, migrate and test** (Python 3.11+, `pip install pandas openpyxl pyyaml rapidfuzz python-stdnum pytest playwright`):

```bash
cp migration/config.example.yaml migration/config.yaml
export ODOO_PASSWORD=admin           # PowerShell: $env:ODOO_PASSWORD="admin" — never committed
scripts/run_all.sh                   # configure → legacy files → dry run → migrate twice → BoMs and rules → UAT → evidence
python scripts/build_docs.py && python scripts/build_site_data.py
```

Module tests: `odoo -d rbtest -i roast_batch --test-tags /roast_batch --stop-after-init` · rule tests: `pytest migration/tests -q`

**Peppol test mode** (needs internet, on the Docker install): before registering, set the system parameter `account_peppol.edi.mode = test`, register the company with EAS 0208, send an invoice and record the result as T-007 in test mode.

## Ground rules followed

- Community is the permanent environment. Enterprise-only features are validated in a separate trial and labelled as such (`docs/environments.md`).
- Peppol in demo mode is reported as **simulated**, never as a real exchange.
- No hand-typed results: the design document, the UAT report and the project site are generated from `output/` by scripts.
- Client, people, VAT numbers and amounts are fictional.
