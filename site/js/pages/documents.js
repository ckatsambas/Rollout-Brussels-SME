(function () {
  const { shot, REPO, reveal } = window.SITE;
  const DOCS = [['D1', 'Business requirements', 'Needs, current pains, as-is and to-be processes, regulatory scope. In French.', 'D1_BRD_fr'],
    ['D2', 'Fit-gap analysis', 'Standard, configuration or code for every requirement, with the edition checked.', 'D2_fit_gap'],
    ['D3', 'Functional design', 'Design per process, the module specification and the full configuration log.', 'D3_FDD_and_config_log'],
    ['D4', 'Test plan and UAT report', 'Results from the run, the issue log and the recommendation.', 'D4_test_plan_and_UAT_report'],
    ['D5', 'Go-live and support', 'Cut-over plan, data freeze, go / no-go criteria and hypercare.', 'D5_golive_support_plan'],
    ['D6', 'User guide', 'One task per screen, per role, and the training plan. In French.', 'D6_guide_utilisateur_fr'],
    ['ENV', 'Environments and sources', 'What was validated in Community versus Enterprise, and the public sources.', 'environments']];
  const SHOTS = [['T-001_sales_order', 'Sales order'], ['T-003_manufacturing_order', 'Manufacturing order'], ['T-003_purchase_order', 'Purchase order'], ['T-004_receipt_with_lot', 'Receipt with lot'],
    ['T-005_roast_batch', 'Roast batch'], ['T-005_roast_yield_pivot', 'Roast yield analysis'], ['T-006_customer_invoice', 'Customer invoice'], ['T-011_delivery_lots', 'Delivery with lot'],
    ['CFG_reordering_rules', 'Reordering rules'], ['CFG_customer_peppol', 'Customer with Peppol'], ['MIG_products', 'Migrated products']];
  document.getElementById('page').innerHTML = `
  <section class="page-head on-green">
    <div class="eyebrow"><b>08</b> Deliverables</div>
    <h1 class="t-hero" style="margin-top:40px">Documents<br>and evidence.</h1>
    <p class="lead dim" style="margin-top:32px">Client documents of two to four pages each, written to be used. The test plan, the design and this site are generated from the run outputs, so they cannot drift from the evidence.</p>
  </section>
  <section class="block on-bone">
    <ol class="rows hair">${DOCS.map(d => `<li class="hair" style="grid-template-columns:96px 1fr auto;align-items:center"><span class="n" style="color:var(--red);opacity:1">${d[0]}</span><div><h3>${d[1]}</h3><p class="dim">${d[2]}</p></div><span style="display:flex;gap:10px"><a class="btn" href="docs/${d[3]}.pdf" target="_blank" rel="noopener">PDF</a><a class="btn" href="docs/${d[3]}.md" target="_blank" rel="noopener">Markdown</a></span></li>`).join('')}
      <li class="hair" style="grid-template-columns:96px 1fr auto;align-items:center"><span class="n" style="color:var(--red);opacity:1">CODE</span><div><h3>Source code</h3><p class="dim">Configuration scripts, migration pipeline, roast_batch module and the acceptance-test runner.</p></div><a class="btn fill" href="${REPO}" target="_blank" rel="noopener">GitHub ↗</a></li></ol>
  </section>
  <section class="block on-green">
    <div class="eyebrow"><b>■</b> Screens from the test run · Odoo 19.0 Community</div>
    <div class="gal" style="margin-top:48px">${SHOTS.map(s => shot(s[0] + '.png', s[1])).join('')}</div>
  </section>`;
  document.head.insertAdjacentHTML('beforeend', `<style>.gal{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:32px}@media(max-width:1000px){.gal{grid-template-columns:1fr}}</style>`);
  reveal();
})();
