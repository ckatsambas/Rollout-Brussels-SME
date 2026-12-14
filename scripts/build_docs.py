"""Build the generated documents from the real run outputs, so the docs can never drift from the evidence.

    python scripts/build_docs.py      -> docs/D3_FDD_and_config_log.md, docs/D4_test_plan_and_UAT_report.md
"""
from __future__ import annotations

import csv
import json
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "output"
uat = json.loads((OUT / "uat_results.json").read_text(encoding="utf-8"))
cut = json.loads((OUT / "cutover_summary.json").read_text(encoding="utf-8"))
cfg_rows = list(csv.DictReader((ROOT / "docs" / "config_log.csv").open(encoding="utf-8")))
R = {r["id"]: r for r in uat["results"]}
_ml = [l for l in open(OUT / "module_tests.log").read().splitlines() if "tests when" in l][-1]
import re as _re
_f, _e, _n = (int(x) for x in _re.search(r"(\d+) failed, (\d+) error\(s\) of (\d+) tests", _ml).groups())
MODULE_TESTS = f"{_n - _f - _e}/{_n} passed ({_f} failed, {_e} errors)"
flow = uat["flow"]
ver = uat["odoo_version"]


def esc(s):
    return str(s).replace("|", "\\|").replace("\n", " ")


# ============================================================================ D3
d3 = [f"""# D3 · Functional Design Document and configuration log

**Client:** Torréfaction Bruxelloise SRL (fictional) · **Odoo:** {ver} Community (Environment A) · **Version:** 1.0, {date.today():%d %b %Y}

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

**Build.** Model `roast.batch` (+ mail tracking), extensions of `mrp.production` (smart button, *Roast batch* header button, mark-done check in `_button_mark_done_sanity_checks`), `product.template` (roasted flag, expected yield), `stock.lot` (reverse links). `TransactionCase` tests: **{MODULE_TESTS}**.

**Known simplifications.** One *main* green lot per batch (the largest); all consumed lots remain on the MO moves. Blends are modelled from one base origin; real post-roast blending would add a blending BoM level. One MO can exceed the 25 kg roaster load: in production, MOs would be split per roast (max quantity on the reordering rule or *Split* on the MO).

## 4. Migration design (summary — details in `migration/` and D4)

Extract → clean → validate → map → import (XML-RPC, external IDs `migration.*`) → reconcile. Open items go in at their incl.-VAT amount against suspense **499000** with no tax (VAT already declared in the legacy system); the opening entry sends 400000/440000 to 499000 too, so 499000 must net to zero. Opening stock is loaded **once** (issue I-01); `--reload-stock` before go-live, `--no-update` after.

Cut-over run results: customers {cut['entities']['customers']['source']} source rows → {cut['entities']['customers']['clean']} imported ({cut['entities']['customers']['rejected']} rejected, {cut['entities']['customers']['merged']} merged); products {cut['entities']['products']['clean']}/{cut['entities']['products']['source']}; stock lines {cut['entities']['inventory']['clean']}/{cut['entities']['inventory']['source']}; open items {cut['entities']['open_invoices']['clean']}/{cut['entities']['open_invoices']['source']}.

## 5. Configuration log (generated from `docs/config_log.csv`)

Environment A · Odoo {ver} · applied by `config/configure.py` · {len(cfg_rows)} settings.

| # | Phase | Area | Setting | Value | Reason |
|---|---|---|---|---|---|"""]
for i, r in enumerate(cfg_rows, 1):
    d3.append(f"| {i} | {r['phase']} | {r['area']} | {esc(r['setting'])} | {esc(r['value'])} | {esc(r['reason'])} |")
d3 += ["", "Screenshots of the resulting screens: `evidence/env_A/` (CFG_*, T-*).", ""]
(ROOT / "docs" / "D3_FDD_and_config_log.md").write_text("\n".join(d3), encoding="utf-8")

# ============================================================================ D4
cnt = {k: sum(1 for r in uat["results"] if r["result"] == k) for k in ("PASS", "FAIL", "NOT RUN")}
pos = [r for r in uat["results"] if r["id"].startswith("T-")]
neg = [r for r in uat["results"] if r["id"].startswith("N-")]
shots = {p.stem.split("_")[0]: p.name for p in sorted((ROOT / "evidence" / "env_A").glob("T-*"))}
d4 = [f"""# D4 · Test & UAT plan and UAT report

**Client:** Torréfaction Bruxelloise SRL (fictional) · **Environment A:** Odoo {ver} Community, database `{uat['db']}` · **Version:** 1.0, {date.today():%d %b %Y}

## 1. Approach

- **Unit level.** `pytest migration/tests` — {open(OUT / 'pytest_rules.txt').read().strip().splitlines()[-1]} (cleaning and validation rules).
  `roast_batch` — Odoo `TransactionCase` tests: {MODULE_TESTS} (`output/module_tests.log`).
- **Migration level.** 30 defects are injected on purpose into the legacy files (`data/legacy/DEFECTS.md`); the pipeline must catch them.
- **End-to-end / UAT.** `uat/run_uat.py` plays the business transaction of the brief through the real Odoo API and checks every expected result. Each test records ID, scenario, steps, expected, actual, pass/fail, evidence, issue, resolution, environment and Odoo version. Nothing in the results table is typed by hand.
- **Environment B** (Enterprise trial) tests are listed with status **NOT RUN** until the trial window (week 4).

## 2. Results at a glance

| | Count |
|---|---:|
| Passed | **{cnt['PASS']}** |
| Failed | **{cnt['FAIL']}** |
| Not run (need Environment B) | **{cnt['NOT RUN']}** |
| Injected migration defects caught | **{cut['catch_rate']}** |

## 3. Positive tests
| ID | Scenario | Expected | Actual (from the run) | Result | Env | Evidence |
|---|---|---|---|---|---|---|"""]
for r in pos:
    ev = r["evidence"] + (f" · `evidence/env_A/{shots[r['id']]}`" if r["id"] in shots else "")
    d4.append(f"| {r['id']} | {esc(r['scenario'])} | {esc(r['expected'])} | {esc(r['actual'])} | **{r['result']}** | {r['env']} | {esc(ev)} |")
d4 += ["", "## 4. Negative tests", "", "| ID | Scenario | Expected | Actual (from the run) | Result | Evidence |", "|---|---|---|---|---|---|"]
for r in neg:
    d4.append(f"| {r['id']} | {esc(r['scenario'])} | {esc(r['expected'])} | {esc(r['actual'])} | **{r['result']}** | {esc(r['evidence'])} |")
b = flow["batch"]
d4 += ["", "## 5. Issue log", "", "| # | Found in | Issue | Resolution | Status |", "|---|---|---|---|---|",
       "| I-01 | T-010, first UAT run | Re-running the migration after the flow reset 4 live stock quants to the opening count (and would have reset AVCO costs) | Opening stock loaded once per quant; `--reload-stock` (pre-go-live only) and `--no-update` (post-go-live) flags; T-010 now also checks that no stock changed | Closed, re-tested PASS |",
       "| I-02 | Pipeline unit tests | `N.V.` was not normalised like `NV`, weakening fuzzy duplicate detection for suppliers | `name_key()` strips dots before removing legal forms; test added | Closed |",
       "| I-03 | First import attempt | Odoo rejected generated NL/CH VAT numbers (checksum) that the pipeline had accepted on format only | Pipeline now validates EU and Swiss VAT with python-stdnum, the same library Odoo uses | Closed |",
       "| I-04 | T-007 | Peppol only in **demo mode** here (no internet in the build workspace) | Repeat in **test mode** on the Docker install (`account_peppol.edi.mode = test` before registration) | Open — week 2/4 |",
       "| I-05 | T-008, T-012 | CODA import and VAT return are Enterprise-only in 19.0 | Run in Environment B during the trial; OCA CODA module noted as Community alternative | Open — week 4 |",
       "| I-06 | Reconciliation | Suspense 499000 shows 2,075.20 EUR = 3 legacy receivables rejected by the rules; stock TB − Odoo = 4,285.09 EUR explained by rejected stock rows (+ one bag never booked) | Client fixes the source rows; re-run imports only those records | Open — client action before cut-over |",
       "", "## 6. UAT report (one page)", "",
       f"**Scope:** the end-to-end transaction of the brief plus 7 negative tests, Environment A, Odoo {ver} Community.",
       "",
       f"**Run:** {cnt['PASS'] + cnt['FAIL']} tests executed, **{cnt['PASS']} passed, {cnt['FAIL']} failed**; {cnt['NOT RUN']} Enterprise tests pending Environment B.",
       "",
       f"**What the flow proved:** {flow['so']} for 100 × {flow['product']} to {flow['customer']} (Horeca price) → reordering created {flow['mo']} (140 units) and {flow['po']} → "
       f"green lot {flow['green_lot_received']} received → {b['name']} roasted {b['qty_in_kg']:.2f} kg into {b['qty_out_kg']:.0f} kg, yield {b['yield_pct']:.1f} % vs {b['expected_yield_pct']:.0f} % expected, "
       f"cost impact {b['cost_impact']:.2f} EUR → delivered lot {flow['delivered_lots'][0][0]} → {flow['invoice']} with 6 % VAT sent as Peppol BIS Billing 3.0 (**simulated**, demo mode) → paid → "
       f"traced back: {flow['trace'][0]}.",
       "",
       "**Open issues:** I-04 (Peppol test mode), I-05 (Enterprise tests), I-06 (client data fixes). None blocks the business flow.",
       "",
       "**Recommendation:** **GO for configuration sign-off and user training**; final go/no-go for production after I-04/I-05 are closed in week 4 and the client has fixed the rejected rows (I-06). See D5 for the go/no-go checklist.",
       ""]
(ROOT / "docs" / "D4_test_plan_and_UAT_report.md").write_text("\n".join(d4), encoding="utf-8")
print("built D3, D4")
