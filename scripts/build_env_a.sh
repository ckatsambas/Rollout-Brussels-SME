#!/usr/bin/env bash
# Rebuild Environment A from zero, exactly as the evidence in output/ and evidence/ was produced.
#   ODOO_BIN="python /path/odoo-bin" ODOO_ARGS="-c odoo.conf" scripts/build_env_a.sh golive
#   Docker: ODOO_BIN="docker compose exec -T odoo odoo" ODOO_ARGS="--db_host=db --db_user=odoo --db_password=odoo"
set -euo pipefail
DB=${1:-golive}
ODOO_BIN=${ODOO_BIN:-"odoo"}
ODOO_ARGS=${ODOO_ARGS:-""}
HERE=$(cd "$(dirname "$0")/.." && pwd)
MODULES=contacts,sale_management,purchase,stock,mrp,account,l10n_be,account_peppol,purchase_stock,sale_stock,mrp_account,stock_account
$ODOO_BIN $ODOO_ARGS -d "$DB" -i base --stop-after-init --without-demo=True
$ODOO_BIN shell $ODOO_ARGS -d "$DB" < "$HERE/scripts/bootstrap_db.py"
$ODOO_BIN $ODOO_ARGS -d "$DB" -i "$MODULES" --stop-after-init
$ODOO_BIN $ODOO_ARGS -d "$DB" -i roast_batch --stop-after-init
echo "Start the server now (e.g. docker compose up -d) then:"
echo "  python config/configure.py base && python migration/pipeline.py && python config/configure.py manufacturing"
