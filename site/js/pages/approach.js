(function () {
  const { D, md, animate } = window.SITE;
  const cls = r => /n\/a/.test(r['Standard Odoo']) ? 'Deliverable' : /Enterprise/.test(r.Edition) ? 'Enterprise' : /Yes/.test(r.Customisation) ? 'Custom' : /^Fit/.test(r['Decision and evidence']) ? 'Standard' : 'Configuration';
  const groups = [['Standard', 'Works as Odoo ships it. Nothing to build, nothing to configure beyond the apps.'], ['Configuration', 'Standard Odoo after settings, rules and master data — applied by a script and logged.'], ['Custom', 'Built, because standard stops here and the business case is clear.'], ['Enterprise', 'Standard, but only in Enterprise: validated in a separate trial, never mixed into Community.']];
  document.getElementById('page').innerHTML = `
  <section class="panel">
    <div class="eyebrow"><b>02</b> Approach</div>
    <div class="fill"><div class="two">
      <div class="rv"><h1 class="t-hero">Standard first.</h1><p class="lead" style="margin-top:28px">Each requirement was checked against Odoo 19.0 itself — by reading the source and testing in the database — and classified before anything was built.</p></div>
      <div class="grid2 stagger">${groups.map(g => { const n = D.fitgap.filter(r => cls(r) === g[0]).length; return `<a class="card" href="#${g[0]}"><div class="big ${g[0] === 'Custom' ? 'red' : ''}" data-count="${n}">0</div><h3 class="t-m" style="margin-top:12px">${g[0]}</h3></a>`; }).join('')}</div>
    </div></div>
  </section>
  ${groups.map(g => { const rows = D.fitgap.filter(r => cls(r) === g[0]); return `
  <section class="panel" id="${g[0]}">
    <div class="eyebrow"><b>■</b> ${g[0]}</div>
    <div class="fill"><div class="two top">
      <div class="rv"><div class="big ${g[0] === 'Custom' ? 'red' : ''}" style="font-size:clamp(80px,9vw,160px)">${rows.length}</div><h2 class="t-xl" style="margin-top:16px">${g[0]}</h2><p class="lead" style="margin-top:20px">${g[1]}</p></div>
      <div class="card rv" style="--d:.15s"><ol class="rows">${rows.map(r => `<li><span class="num">${r.ID}</span><div><h3>${md(r.Requirement)}</h3><p class="muted">${md(r['Decision and evidence'])}</p></div></li>`).join('')}</ol></div>
    </div></div>
  </section>`; }).join('')}
  <section class="panel">
    <div class="eyebrow"><b>■</b> A decision not to customise</div>
    <div class="fill"><div class="two">
      <h2 class="t-xl rv">Roast loss<br>stays standard.</h2>
      <div class="card rv" style="--d:.15s"><p class="t-m" style="text-align:left">Modelling the 16 % weight loss as a by-product on the bill of materials was the obvious idea. I rejected it.</p>
        <p class="muted" style="margin-top:18px">The loss is water and chaff that never exists as stock, and a fake by-product would distort inventory valuation. Standard Odoo already handles it when the bill of materials consumes 1.19 kg of green coffee per roasted kilo and the roaster records the real weight. What standard lacks is only the comparison — yield against expected, and what it costs — so that is all the custom module adds.</p></div>
    </div></div>
    <div class="foot"><a class="go" href="docs/D2_fit_gap.pdf" target="_blank" rel="noopener">Fit-gap document (PDF)</a><a class="go" href="migration.html">Next: data migration</a></div>
  </section>`;
  animate();
})();
