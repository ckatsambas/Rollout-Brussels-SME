(function () {
  const { D, esc, md, reveal } = window.SITE;
  const cls = r => /n\/a/.test(r['Standard Odoo']) ? 'Deliverable' : /Enterprise/.test(r.Edition) ? 'Enterprise' : /Yes/.test(r.Customisation) ? 'Custom' : /^Fit/.test(r['Decision and evidence']) ? 'Standard' : 'Configuration';
  const groups = [['Standard', 'Works as Odoo ships it.', 'on-bone'], ['Configuration', 'Standard Odoo after settings, rules and master data.', 'on-green'], ['Custom', 'Built, because standard stops here and the business case is clear.', 'on-red'], ['Enterprise', 'Standard, but only in Enterprise: validated in a separate trial.', 'on-bone']];
  document.getElementById('page').innerHTML = `
  <section class="page-head on-green">
    <div class="eyebrow"><b>03</b> Approach</div>
    <h1 class="t-hero" style="margin-top:40px">Standard first.</h1>
    <p class="lead dim" style="margin-top:32px">Each requirement from the business requirements document was checked against Odoo 19.0 itself — by reading the source and testing in the database — and classified before anything was built.</p>
  </section>
  ${groups.map((g, gi) => { const rows = D.fitgap.filter(r => cls(r) === g[0]); return `
  <section class="block ${g[2]}">
    <div class="grp"><div><p class="big">${rows.length}</p><h2 class="t-l" style="margin-top:20px">${g[0]}</h2><p class="dim" style="margin-top:12px;max-width:32ch">${g[1]}</p></div>
    <ol class="rows hair">${rows.map(r => `<li class="hair"><span class="n">${esc(r.ID)}</span><div><h3>${md(r.Requirement)}</h3><p class="dim">${md(r['Decision and evidence'])}</p>${r.Configuration && r.Configuration !== '—' ? `<p style="margin-top:8px;font-size:15px">${md(r.Configuration)}</p>` : ''}</div></li>`).join('')}</ol></div>
  </section>`; }).join('')}
  <section class="panel on-green">
    <div class="eyebrow"><b>■</b> A decision not to customise</div>
    <div class="fill"><div class="grp" style="align-items:start">
      <h2 class="t-xl">Roast loss stays standard.</h2>
      <div class="lead" style="max-width:none"><p>Modelling the 16 % weight loss as a by-product on the bill of materials was the obvious idea. I rejected it: the loss is water and chaff that never exists as stock, and a fake by-product would distort inventory valuation.</p>
      <p style="margin-top:20px" class="dim">Standard Odoo already handles it when the bill of materials consumes 1.19 kg of green coffee per roasted kilo and the roaster records the real weight. What standard lacks is only the comparison — yield against expected, and what it costs — so that is all the custom module adds.</p></div>
    </div></div>
    <div class="foot"><a class="go" href="docs/D2_fit_gap.pdf" target="_blank" rel="noopener">Full fit-gap document (PDF)</a><a class="go" href="migration.html">Next: data migration</a></div>
  </section>`;
  document.head.insertAdjacentHTML('beforeend', `<style>.grp { display:grid; grid-template-columns: minmax(0,4fr) minmax(0,8fr); gap: clamp(32px,6vw,120px); } @media (max-width:1000px){ .grp { grid-template-columns:1fr; } }</style>`);
  reveal();
})();
