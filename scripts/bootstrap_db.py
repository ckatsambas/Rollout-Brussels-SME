"""Run inside `odoo-bin shell` BEFORE installing Accounting, so l10n_be is picked as fiscal localization.

    odoo-bin shell -d golive < scripts/bootstrap_db.py          (Docker: see README, 'Build Environment A')
"""
c = env.company  # noqa: F821  (provided by odoo-bin shell)
c.write({
    "name": "Torréfaction Bruxelloise SRL",
    "country_id": env.ref("base.be").id,  # noqa: F821
    "currency_id": env.ref("base.EUR").id,  # noqa: F821
    "vat": "BE0477472701",
    "company_registry": "0477472701",
    "street": "Rue de la Torréfaction 12", "zip": "1070", "city": "Anderlecht",
})
env["res.lang"]._activate_lang("fr_BE")  # noqa: F821
env.cr.commit()  # noqa: F821
print("bootstrap ok:", c.name, c.country_id.code)
