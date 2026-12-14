#!/usr/bin/env bash
# Full reproducible run against a freshly built Environment A (server running, ODOO_PASSWORD set):
#   1 base configuration  2 legacy files  3 dry run  4 migration  5 migration again (idempotency)
#   6 manufacturing configuration  7 module tests are run separately (see README)  8 UAT  9 evidence
set -euo pipefail
cd "$(dirname "$0")/.."
PY=${PY:-python}
rm -f docs/config_log.csv
$PY config/configure.py base
$PY migration/generate_legacy_data.py
$PY migration/pipeline.py --dry-run > output/dry_run_console.txt
$PY migration/pipeline.py
$PY migration/pipeline.py
# freeze the cut-over evidence: T-010 re-runs the pipeline after the flow has moved stock
for f in reconciliation.md import_summary.md summary.json catch_rate.md; do cp "output/$f" "output/cutover_$f"; done
$PY config/configure.py manufacturing
$PY uat/run_uat.py
$PY uat/capture_evidence.py || echo "evidence capture skipped (needs playwright + chromium)"
