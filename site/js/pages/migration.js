(function () {
  const { D, esc, eur, animate, filters } = window.SITE, K = D.kpis, E = D.entities, rc = D.recon;
  const names = { customers: 'Customers', suppliers: 'Suppliers', products: 'Products', inventory: 'Stock lines', open_invoices: 'Open invoices', opening_balances: 'Trial balance lines' };
  const ents = Object.keys(E), rents = [...new Set(D.rejected.map(r => r.entity))];
  document.getElementById('page').innerHTML = `
  <section class="panel">
    <div class="eyebrow"><b>04</b> Data migration</div>
    <div class="fill"><div class="two">
      <div class="rv"><h1 class="t-hero"><span data-count="${K.defects_caught}">0</span> of ${K.defects_total}.</h1>
        <p class="lead" style="margin-top:28px">The legacy Excel files were generated with ${K.defects_total} defects planted on purpose, so the pipeline’s catch rate is measured, not claimed. It caught all of them and raised no false alarm.</p></div>
      <div class="card rv" style="--d:.15s"><span class="label">Six stages</span>
        <ol class="rows" style="margin-top:18px">${[['Extract', 'Every row kept with its file and row number'], ['Clean', 'VAT, names, decimals, dates, units, terms'], ['Validate', 'Mod-97 VAT, Belgian tax rates, lots, totals, duplicates'], ['Map', 'A mapping file to Odoo models and fields'], ['Import', 'Upsert on external IDs — re-runs never duplicate'], ['Reconcile', 'Counts, stock value, open items, trial balance']].map((s, i) => `<li><span class="num">0${i + 1}</span><div><h3>${s[0]}</h3><p class="muted">${s[1]}</p></div></li>`).join('')}</ol></div>
    </div></div>
  </section>

  <section class="panel">
    <div class="eyebrow"><b>■</b> What went in</div>
    <div class="fill">
      <div class="two"><h2 class="t-xl rv">${D.entities.customers.clean + D.entities.suppliers.clean + D.entities.products.clean} master records, opening stock, open items and the trial balance.</h2>
        <p class="lead rv" style="--d:.1s">Stock lines are combined per product, location and lot before import. A second run on the same files created ${K.rerun_created} records; the first created ${K.first_created}.</p></div>
      <div class="grid3 stagger">${ents.map(e => `<div class="card"><div class="big"><span data-count="${E[e].clean}">0</span><small>/ ${E[e].source}</small></div><h3 class="t-m" style="margin-top:12px">${names[e]}</h3><p class="muted" style="font-size:14.5px;margin-top:4px">${E[e].rejected} rejected · ${E[e].merged} merged · ${E[e].flagged} flagged</p></div>`).join('')}</div>
    </div>
  </section>

  <section class="panel">
    <div class="eyebrow"><b>■</b> Reconciliation</div>
    <div class="fill">
      <div class="two"><h2 class="t-xl rv">Does Odoo match the legacy books?</h2><p class="lead rv" style="--d:.1s">Three checks against the accountant’s trial balance. Where they differ, the difference is traced to the exact rows the rules rejected.</p></div>
      <div class="grid3 stagger">${[['Opening stock', 'Matches', 'ok', [['Cleaned legacy count', eur(rc.stock_value_legacy)], ['In Odoo', eur(rc.stock_value_odoo)], ['Trial balance', eur(rc.tb_stock)], ['Explained by rejected rows', eur(rc.tb_stock - rc.stock_value_odoo)]]],
          ['Receivables', 'Gap explained', 'hot', [['Open invoices in Odoo', eur(rc.ar_odoo)], ['Trial balance 400000', eur(rc.ar_tb)], ['Three rejected invoices', eur(rc.rejected_ar)]]],
          ['Suspense 499000', 'Client action', 'hot', [['Payables vs trial balance', '0.00'], ['Balance after migration', eur(rc.suspense)], ['Clears after the fix', 're-run']]]]
        .map(c => `<div class="card"><div style="display:flex;justify-content:space-between;align-items:center;gap:12px"><h3 class="t-m">${c[0]}</h3><span class="tag ${c[2]}">${c[1]}</span></div><dl class="kv" style="margin-top:16px">${c[3].map(l => `<div><dt>${l[0]}</dt><dd>${l[1]}</dd></div>`).join('')}</dl></div>`).join('')}</div>
    </div>
  </section>

  <section class="panel">
    <div class="eyebrow"><b>■</b> Rejected rows · each with its rule and a fix</div>
    <div class="fill" style="justify-content:flex-start;padding-top:24px">
      <div class="filters" id="rf"><button class="on" data-f="all">All ${D.rejected.length}</button>${rents.map(e => `<button data-f="${e}">${names[e]} ${D.rejected.filter(r => r.entity === e).length}</button>`).join('')}</div>
      <div class="card scroll-x rv"><table class="tbl"><thead><tr><th>Source row</th><th>Record</th><th>Value</th><th>Rule</th><th>Suggested fix</th></tr></thead><tbody>
        ${D.rejected.map(r => `<tr data-e="${r.entity}"><td class="m">${esc(r.file.replace('.xlsx', ''))} · ${esc(r.row)}</td><td class="k">${esc(r.key || '—')}</td><td>${esc(r.field)}: <code>${esc(r.value || 'empty')}</code></td><td><span class="tag" style="color:var(--red)">${esc(r.rule.replace(/_/g, ' '))}</span></td><td class="muted">${esc(r.suggested_fix)}</td></tr>`).join('')}
      </tbody></table></div>
      <div class="card rv"><span class="label">Duplicates merged</span><ol class="rows" style="margin-top:16px">${D.duplicates.map(d => `<li><span class="num">${esc(d.duplicate)}</span><div><h3>${esc(d.duplicate_name)} → ${esc(d.survivor_name)} <span class="muted" style="font-weight:400">(${esc(d.survivor)})</span></h3><p class="muted">${esc(d.method)}</p></div></li>`).join('')}</ol></div>
    </div>
    <div class="foot"><a class="go" href="testing.html">Next: testing and go-live</a></div>
  </section>`;
  filters(document.getElementById('rf'), 'tr[data-e]', 'e');
  animate();
})();
