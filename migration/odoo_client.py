"""Thin XML-RPC client with external-ID upsert (the idempotency mechanism).

Every migrated record gets an ir.model.data entry `migration.<prefix>_<legacy id>`.
upsert(): look the external ID up; update if found, create (and register the ID) if not.
Re-running the pipeline therefore never creates a second record.

Note: Odoo 19 still serves /xmlrpc/2 but documents it as deprecated in favour of the
JSON-2 API. Only this file talks to Odoo, so switching transport is a one-file change.
"""
from __future__ import annotations

import os
import xmlrpc.client

MODULE = "migration"


class Odoo:
    def __init__(self, url: str, db: str, user: str, password: str | None = None):
        self.url, self.db = url.rstrip("/"), db
        password = password or os.environ.get("ODOO_PASSWORD")
        if not password:
            raise SystemExit("Set ODOO_PASSWORD in the environment (never put it in config.yaml).")
        common = xmlrpc.client.ServerProxy(f"{self.url}/xmlrpc/2/common", allow_none=True)
        self.version = common.version()
        self.uid = common.authenticate(db, user, password, {})
        if not self.uid:
            raise SystemExit(f"Login failed for {user} on {db}")
        self._pw = password
        self._obj = xmlrpc.client.ServerProxy(f"{self.url}/xmlrpc/2/object", allow_none=True)
        self.stats: dict[str, dict[str, int]] = {}

    # ------------------------------------------------------------- raw calls
    def call(self, model: str, method: str, *args, **kw):
        return self._obj.execute_kw(self.db, self.uid, self._pw, model, method, list(args), kw)

    def button(self, model: str, method: str, ids: list, **kw):
        """Call a UI button method. Buttons often return actions holding None, which XML-RPC cannot
        marshal; the work is already done server-side, so that specific fault is not an error."""
        try:
            return self.call(model, method, ids, **kw)
        except xmlrpc.client.Fault as e:
            if "cannot marshal None" in e.faultString:
                return None
            raise

    def search_read(self, model, domain, fields, **kw):
        return self.call(model, "search_read", domain, fields=fields, **kw)

    def ref(self, xmlid: str) -> int | None:
        module, name = xmlid.split(".", 1)
        r = self.search_read("ir.model.data", [("module", "=", module), ("name", "=", name)], ["res_id"], limit=1)
        return r[0]["res_id"] if r else None

    # ------------------------------------------------------------- idempotent upsert
    def upsert(self, model: str, xid: str, vals: dict, update: bool = True, module: str = MODULE) -> tuple[int, str]:
        """Return (id, 'created' | 'updated' | 'unchanged')."""
        st = self.stats.setdefault(model, {"created": 0, "updated": 0, "unchanged": 0})
        rid = self.ref(f"{module}.{xid}")
        if rid:
            exists = self.call(model, "search_count", [("id", "=", rid)], context={"active_test": False})
            if exists:
                if update and vals:
                    self.call(model, "write", [rid], vals)
                    st["updated"] += 1
                    return rid, "updated"
                st["unchanged"] += 1
                return rid, "unchanged"
            # record deleted by hand: drop the stale external ID and recreate
            stale = self.search_read("ir.model.data", [("module", "=", module), ("name", "=", xid)], ["id"])
            self.call("ir.model.data", "unlink", [s["id"] for s in stale])
        rid = self.call(model, "create", vals)
        if isinstance(rid, list):
            rid = rid[0]
        self.call("ir.model.data", "create", {"module": module, "name": xid, "model": model, "res_id": rid, "noupdate": True})
        st["created"] += 1
        return rid, "created"

    def count_xids(self, model: str, prefix: str) -> int:
        return self.call("ir.model.data", "search_count", [("module", "=", MODULE), ("model", "=", model), ("name", "=like", f"{prefix}%")])
