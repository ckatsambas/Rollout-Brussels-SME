(function () {
  const { D, esc, eur, reveal, filters } = window.SITE, K = D.kpis, E = D.entities, rc = D.recon;
  const names = { customers: 'Customers', suppliers: 'Suppliers', products: 'Products', inventory: 'Stock lines', open_invoices: 'Open invoices', opening_balances: 'Trial balance' };
  const ents = Object.keys(E);
  const rents = [...new Set(D.rejected.map(r => r.entity))];
  document.getElementById('page').innerHTML = `
  <section class="page-head on-green">
    <div class="eyebrow"><b>05</b> Data migration</div>
    <h1 class="t-hero" style="margin-top:40px">${K.defects_caught} of ${K.defects_total}.</h1>
    <p class="lead dim" style="margin-top:32px">The legacy Excel files were generated with ${K.defects_total} defects planted on purpose — mixed VAT formats, ambiguous decimals, duplicates, invalid tax rates, missing lots — so the pipeline’s catch rate is measured, not claimed. It caught all of them and raised no false alarm.</p>
  </section>

  <section class="block on-bone">
    <div class="eyebrow"><b>■</b> Six stages</div>
    <div class="cols c3 hair" style="margin-top:48px">${[['Extract', 'Every row is kept with its file and row number, untouched.'], ['Clean', 'VAT numbers, names, decimals, dates, units and payment terms normalised.'], ['Validate', 'Belgian mod-97 VAT check, Belgian tax rates, lots, totals, duplicates by VAT and by name.'], ['Map', 'A mapping file turns legacy columns into Odoo models and fields.'], ['Import', 'Upsert on external IDs: running it again never creates a duplicate.'], ['Reconcile', 'Record counts, stock quantity and value, open items and the trial balance.']]
      .map((s, i) => `<div class="hair"><span style="font:500 13px var(--mono);color:var(--red)">0${i + 1}</span><p class="t-m" style="margin-top:14px">${s[0]}</p><p class="dim" style="margin-top:8px;font-size:15px">${s[1]}</p></div>`).join('')}</div>
  </section>

  <section class="block on-green">
    <div class="eyebrow"><b>■</b> What went in</div>
    <div class="cols c3 hair" style="margin-top:48px">${ents.map(e => `<div class="hair"><p class="big" style="font-size:clamp(56px,6vw,104px)">${E[e].clean}<small>/ ${E[e].source}</small></p><p style="margin-top:16px;font-weight:600">${names[e]}</p><p class="dim" style="font-size:15px">${E[e].rejected} rejected · ${E[e].merged} merged · ${E[e].flagged} flagged</p></div>`).join('')}</div>
    <p class="dim" style="margin-top:32px;max-width:70ch">Stock lines are combined per product, location and lot before import. A second run on the same files created ${K.rerun_created} records; the first created ${K.first_created}.</p>
  </section>

  <section class="block on-bone">
    <div class="eyebrow"><b>■</b> Does Odoo match the legacy books?</div>
    <div class="cols c3 hair" style="margin-top:48px">
      ${[['Opening stock', 'Matches', [['Cleaned legacy count', eur(rc.stock_value_legacy)], ['In Odoo', eur(rc.stock_value_odoo)], ['Trial balance', eur(rc.tb_stock)], ['Explained by rejected rows', eur(rc.tb_stock - rc.stock_value_odoo)]]],
         ['Receivables', 'Gap explained', [['Open invoices in Odoo', eur(rc.ar_odoo)], ['Trial balance 400000', eur(rc.ar_tb)], ['Three rejected invoices', eur(rc.rejected_ar)]]],
         ['Suspense 499000', 'Client action', [['Payables vs trial balance', '0.00'], ['Balance after migration', eur(rc.suspense)], ['Clears after the fix', 're-run']]]]
        .map(c => `<div class="hair"><p class="t-m">${c[0]}</p><p style="margin:12px 0 24px"><span class="tag ${c[1] === 'Matches' ? 'green' : 'solid'}">${c[1]}</span></p>${c[2].map(l => `<div style="display:flex;justify-content:space-between;gap:16px;padding:10px 0;border-top:1px solid rgba(15,55,43,.18)"><span class="dim">${l[0]}</span><b>${l[1]}</b></div>`).join('')}</div>`).join('')}
    </div>
  </section>

  <section class="block on-green">
    <div class="eyebrow"><b>■</b> Rejected rows · each with its rule and a fix</div>
    <div class="filters" id="rf" style="margin-top:40px"><button class="on" data-f="all">All ${D.rejected.length}</button>${rents.map(e => `<button data-f="${e}">${names[e]} ${D.rejected.filter(r => r.entity === e).length}</button>`).join('')}</div>
    <div class="scroll-x"><table class="tbl"><thead><tr><th>Source row</th><th>Record</th><th>Value</th><th>Rule</th><th>Suggested fix</th></tr></thead><tbody>
      ${D.rejected.map(r => `<tr data-e="${r.entity}"><td class="m">${esc(r.file.replace('.xlsx', ''))} · ${esc(r.row)}</td><td class="k">${esc(r.key || '—')}</td><td>${esc(r.field)}: <code>${esc(r.value || 'empty')}</code></td><td><span class="tag" style="color:var(--red)">${esc(r.rule.replace(/_/g, ' '))}</span></td><td class="dim">${esc(r.suggested_fix)}</td></tr>`).join('')}
    </tbody></table></div>
  </section>

  <section class="block on-bone">
    <div class="eyebrow"><b>■</b> Duplicates merged</div>
    <ol class="rows hair" style="margin-top:40px">${D.duplicates.map(d => `<li class="hair"><span class="n">${esc(d.duplicate)}</span><div><h3>${esc(d.duplicate_name)} → ${esc(d.survivor_name)} <span class="dim" style="font-weight:400">(${esc(d.survivor)})</span></h3><p class="dim">${esc(d.method)}</p></div></li>`).join('')}</ol>
    <div class="foot"><a class="go" href="testing.html">Next: testing and go-live</a></div>
  </section>`;
  filters(document.getElementById('rf'), 'tr[data-e]', 'e');
  reveal();
})();
