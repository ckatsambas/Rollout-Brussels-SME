# D5 · Go-live & support plan

**Client:** Torréfaction Bruxelloise SRL (fictional) · **Target go-live:** Monday 4 January 2027 · **Cut-over date:** 31 December 2026 · **Version:** 1.0

## 1. Cut-over timeline

| When | Step | Owner | Done when |
|---|---|---|---|
| D−10 (21 Dec) | Final UAT sign-off on Env A; Enterprise items closed in Env B (I-05) | Consultant + owner | D4 updated, no open blocking issue |
| D−10 | Peppol: production registration of BE0477472701 (EAS 0208) — **test mode verified first** (I-04) | Consultant | Participant state "receiver" in production |
| D−7 (24 Dec) | Client fixes the rows in `rejected.csv` (19) and reviews `flagged.csv` (incl. 2 fuzzy merges) | Admin + accountant | Re-run of the dry run shows only accepted exceptions |
| D−2 (29 Dec, 18:00) | **Data freeze**: no new customers/products in Excel; purchases and sales still recorded on paper/legacy | Everyone | Freeze e-mail sent |
| D−1 (30 Dec) | Last stock count per location and lot (green coffee by bag label) | Warehouse | Count sheets signed |
| D0 (31 Dec) | Final legacy exports; trial balance at 31 Dec from the accountant | Accountant | 6 files in `data/legacy/` |
| D0 | `pipeline.py --dry-run` → review → `pipeline.py` → reconciliation | Consultant | `reconciliation.md` all ✅ or explained |
| D0 | Production DB backup; legacy package set to read-only | Consultant | Backup restored once as a test |
| D+1..2 (1–3 Jan) | Smoke test in production: 1 quote, 1 MO with roast batch, 1 Peppol invoice to a friendly customer | Consultant + key users | All green |
| **D+4 (4 Jan)** | **Go-live** | All | First real order in Odoo |

## 2. Go / no-go criteria (decided D0, 18:00)

| # | Criterion | Go if |
|---|---|---|
| 1 | Record counts | Every entity ✅ in the reconciliation |
| 2 | Stock value | Odoo = cleaned legacy count; TB difference explained row by row |
| 3 | Open items | Receivables/payables = trial balance, or difference = listed rejected items |
| 4 | Suspense 499000 | Zero, or equal to a documented list the accountant accepts |
| 5 | Peppol | Production registration active; one test invoice received by a customer |
| 6 | Critical tests | T-001..T-011 and N-007 PASS in the production copy |
| 7 | People | Each role trained (D6) and has logged in once |
| 8 | Fallback | Legacy package still readable; paper procedure printed |

**No-go → fallback:** stay on Excel + legacy package for one more week; nothing posted in Odoo is lost (new run on a fresh copy).

## 3. Hypercare (weeks 1–4)

| Week | Coverage | Focus |
|---|---|---|
| 1 | On site 3 days + same-day remote | First Peppol invoices, first roasts with batches, receipts with lots |
| 2 | On site 1 day + next-business-day remote | Reordering rule tuning (min/max), first CODA import and reconciliation |
| 3–4 | Remote, weekly check-in | First VAT period close (Intervat), roast yield review with the owner |

Daily during week 1 (15 min, 16:30): open issues, Peppol rejections, negative stock, MOs without batch.

## 4. Support model after hypercare

| Severity | Example | Response | Fix target |
|---|---|---|---|
| P1 — blocking | Cannot invoice / Peppol down / cannot close MOs | 2 working hours | Same day (workaround) |
| P2 — degraded | Wrong price on a pricelist, a report fails | 1 working day | 3 working days |
| P3 — question | "How do I…" | 2 working days | Guide update |

Channel: shared mailbox + ticket list; key user per area answers first-line questions (sales: Sophie, warehouse: Karim, roasting: Lucas, accounting: Nathalie — fictional).

## 5. Risks at go-live

| Risk | Mitigation |
|---|---|
| A customer is not reachable on Peppol | Odoo falls back to e-mail/PDF; list checked with the partner verification state before D0 |
| Roasters forget the batch | It cannot be forgotten: the MO will not close (N-007) |
| Lots not written on the bags at receipt | Receipt cannot be validated without lot; lot labels printed from Odoo |
| Opening stock re-loaded by mistake | Pipeline refuses to touch loaded stock unless `--reload-stock` (I-01); after D0, `--no-update` only |
