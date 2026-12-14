(function () {
  const { D, esc, eur, R, status, animate } = window.SITE, K = D.kpis, F = D.flow, B = F.batch, rc = D.recon;
  const cls = r => /n\/a/.test(r['Standard Odoo']) ? 'Deliverable' : /Enterprise/.test(r.Edition) ? 'Enterprise' : /Yes/.test(r.Customisation) ? 'Custom' : /^Fit/.test(r['Decision and evidence']) ? 'Standard' : 'Configuration';
  const fg = k => D.fitgap.filter(r => cls(r) === k).length;
  const STEPS = [['Quote', 'Sales', 'Horeca price applied: 23.92 EUR net (list 26.00).', 'T-001'], ['Confirm', 'Sales', 'Nothing on hand; the delivery waits for production.', 'T-002'],
    ['Replenish', 'Supply', `Rules create ${F.mo} (140 units) and ${F.po} (707 kg).`, 'T-003'], ['Receive', 'Supply', `Green coffee received with lot ${F.green_lot_received}.`, 'T-004'],
    ['Roast', 'Production', `${B.name}: ${B.qty_in_kg} kg in, ${B.qty_out_kg} kg out, yield ${B.yield_pct.toFixed(1)} %.`, 'T-005'], ['Deliver', 'Sales', `Shipped with finished lot ${F.delivered_lots[0][0]}.`, 'T-011'],
    ['Invoice', 'Accounting', `${F.invoice}: 2,392.00 + 6 % VAT = 2,535.52 EUR.`, 'T-006'], ['Peppol', 'Accounting', 'UBL BIS 3.0 sent — simulated in demo mode.', 'T-007'],
    ['Paid', 'Accounting', 'Payment registered; nothing outstanding.', 'T-009'], ['Trace', 'Quality', 'Delivered lot → roast batch → green lot → supplier.', 'T-011']];

  document.getElementById('home').innerHTML = `
  <section class="panel">
    <div class="eyebrow"><b>■</b> Odoo implementation · Brussels · ${esc(D.project.odoo)}</div>
    <div class="fill"><div class="two">
      <div class="rv"><h1 class="t-hero" style="font-size:clamp(46px,6.2vw,112px)">From Excel<br>to Odoo&nbsp;19,<br>end to end.</h1>
        <p class="lead" style="margin-top:32px">A full rollout for a fictional Brussels coffee roaster: requirements, fit-gap, Belgian localization with Peppol, a reconciled data migration, one custom module, acceptance tests and a go-live plan.</p></div>
      <div class="card rv" style="--d:.15s">
        <span class="label">Project at a glance</span>
        <dl class="kv" style="margin-top:18px">${[['Client', 'Torréfaction Bruxelloise SRL'], ['Business', 'Coffee roaster, B2B wholesale, ~25 people'], ['Role', 'Functional consultant / business analyst'], ['Apps', 'Sales · Purchase · Inventory · Manufacturing · Accounting'], ['Localization', 'Belgium: PCMN, 6 % / 21 % VAT, Peppol'], ['Author', 'Christos Katsampas · Dec 2026']].map(f => `<div><dt>${f[0]}</dt><dd>${f[1]}</dd></div>`).join('')}</dl>
        <div class="grid3" style="margin-top:24px;padding-top:24px;border-top:2px solid var(--green)">
          <div><div class="big" style="font-size:44px"><span data-count="${K.tests_pass}">0</span><small>/${K.tests_pass + K.tests_fail + K.tests_notrun}</small></div><p class="muted" style="font-size:13.5px;margin-top:8px">tests passed</p></div>
          <div><div class="big" style="font-size:44px"><span data-count="${K.defects_caught}">0</span><small>/${K.defects_total}</small></div><p class="muted" style="font-size:13.5px;margin-top:8px">defects caught</p></div>
          <div><div class="big red" style="font-size:44px"><span data-count="${K.customisations}">0</span></div><p class="muted" style="font-size:13.5px;margin-top:8px">customisations</p></div>
        </div>
      </div>
    </div></div>
    <div class="foot"><a class="next" href="#problem">Scroll · the problem ↓</a></div>
  </section>

  <section class="panel" id="problem">
    <div class="eyebrow"><b>01</b> The problem and the outcome</div>
    <div class="fill"><div class="two even top">
      <div class="rv"><h2 class="t-xl">Excel, PDFs<br>and guesswork.</h2>
        <p class="lead" style="margin-top:24px">B2B e-invoicing became mandatory in Belgium on 1 January 2026. That deadline exposed everything else.</p>
        <ol class="rows" style="margin-top:32px">${['Invoices sent as PDFs by e-mail', 'Stock kept in Excel and wrong; green coffee runs out', 'No link between green lot, roast and delivery', 'Roasting loss never measured, so cost is guessed', 'Bank statements reconciled by hand'].map((t, i) => `<li><span class="num">0${i + 1}</span><h3 style="font-weight:500">${t}</h3></li>`).join('')}</ol></div>
      <div class="card rv" style="--d:.15s"><span class="label">After, in Odoo</span><h2 class="t-l" style="margin-top:14px">One system, traceable end to end.</h2>
        <ol class="rows" style="margin-top:28px">${[['Peppol e-invoices', 'BIS Billing 3.0 with 6 % / 21 % VAT and fiscal positions'], ['Stock that plans itself', 'Reordering rules create manufacturing and purchase orders'], ['Lots everywhere', 'Every bag, roast and delivery traceable in one chain'], ['Roast cost, measured', 'Yield, loss and cost per batch against the expected 84 %'], ['Bank matching', 'CODA statements imported and reconciled (Enterprise)']].map((t, i) => `<li><span class="num">0${i + 1}</span><div><h3>${t[0]}</h3><p class="muted">${t[1]}</p></div></li>`).join('')}</ol></div>
    </div></div>
  </section>

  <section class="panel">
    <div class="eyebrow"><b>02</b> Approach</div>
    <div class="fill"><div class="two top">
      <div class="rv"><h2 class="t-xl">Standard first.<br>Code only where it stops.</h2>
        <p class="lead" style="margin-top:24px">Every requirement was checked against Odoo 19.0 itself — in the source and in the database — and classified before anything was built.</p>
        <div class="grid2 stagger" style="margin-top:40px">${[['Standard', fg('Standard'), 'works as shipped'], ['Configuration', fg('Configuration'), 'standard after settings'], ['Custom', fg('Custom'), 'two customisations'], ['Enterprise', fg('Enterprise'), 'validated separately']]
          .map(c => `<div style="border-top:1px solid var(--b20);padding-top:16px"><div class="big ${c[0] === 'Custom' ? 'red' : ''}" data-count="${c[1]}">0</div><p class="k" style="margin-top:10px">${c[0]}</p><p class="muted" style="font-size:14.5px">${c[2]}</p></div>`).join('')}</div></div>
      <div class="stack rv" style="--d:.15s;display:grid;gap:var(--gap)">
        <div class="card"><span class="label">A decision not to customise</span><h3 class="t-m" style="margin-top:12px">Roast loss stays standard.</h3>
          <p class="muted" style="margin-top:12px">A by-product called "roast loss" on the bill of materials was the obvious idea. Rejected: the loss is water and chaff that never exists as stock, and a fake by-product distorts valuation. Standard Odoo handles it when the BoM consumes 1.19 kg of green coffee per roasted kilo.</p></div>
        <div class="card"><span class="label">Verified in the 19.0 source</span>
          <dl class="kv" style="margin-top:12px">${[['Peppol send / receive', 'Community'], ['Purchase approval > EUR 5,000', 'Community'], ['CODA bank import', 'Enterprise'], ['VAT return / Intervat', 'Enterprise']].map(f => `<div><dt>${f[0]}</dt><dd>${f[1] === 'Enterprise' ? `<span class="red">${f[1]}</span>` : f[1]}</dd></div>`).join('')}</dl></div>
      </div>
    </div></div>
    <div class="foot"><a class="go" href="approach.html">The full fit-gap</a></div>
  </section>

  <section class="panel">
    <div class="eyebrow"><b>03</b> The transaction</div>
    <div class="fill">
      <div class="two"><h2 class="t-xl rv">One order, through every part of the business.</h2>
        <p class="lead rv" style="--d:.1s">${esc(F.customer)} orders 100 × ${esc(F.product)}. The acceptance-test script runs it through the real database, step by step. Pick a step.</p></div>
      <div class="strip stagger" id="strip">${STEPS.map((s, i) => `<button type="button" data-i="${i}" class="${i === 4 ? 'on' : ''}"><span class="num">${String(i + 1).padStart(2, '0')}</span><span class="t">${s[0]}</span><span class="a">${s[1]}</span></button>`).join('')}</div>
      <div class="card rv" id="stepcard" style="display:grid;grid-template-columns:auto 1fr auto;gap:32px;align-items:center"></div>
    </div>
    <div class="foot"><a class="go" href="transaction.html">Every step with its Odoo screen</a></div>
  </section>

  <section class="panel">
    <div class="eyebrow"><b>04</b> Data migration</div>
    <div class="fill"><div class="two">
      <div class="rv"><div class="big" style="font-size:clamp(88px,11vw,200px)"><span data-count="${K.defects_caught}">0</span>/${K.defects_total}</div>
        <h2 class="t-l" style="margin-top:20px">defects planted in six legacy spreadsheets — all caught.</h2>
        <p class="lead" style="margin-top:20px">Mixed VAT formats, ambiguous decimals, duplicates, invalid tax rates, missing lots. Each rejected row comes back with its rule and a fix; a second run creates ${K.rerun_created} records.</p></div>
      <div class="card rv" style="--d:.15s"><span class="label">Does Odoo match the legacy books?</span>
        <ol class="rows" style="margin-top:20px">
          <li><span class="num" style="color:var(--green)">✓</span><div><h3>Opening stock · ${eur(rc.stock_value_odoo)} EUR</h3><p class="muted">Equal to the cleaned legacy count; the gap to the trial balance is explained row by row.</p></div></li>
          <li><span class="num">!</span><div><h3>Receivables · ${eur(rc.ar_tb - rc.ar_odoo)} EUR gap</h3><p class="muted">Exactly the three invoices the rules rejected — found by the reconciliation.</p></div></li>
          <li><span class="num">!</span><div><h3>Suspense 499000 · ${eur(rc.suspense)} EUR</h3><p class="muted">Clears to zero once the client fixes those rows and the pipeline runs again.</p></div></li>
        </ol>
        <div class="grid3" style="margin-top:20px;padding-top:20px;border-top:2px solid var(--green)">${[['customers', 'Customers'], ['products', 'Products'], ['open_invoices', 'Open invoices']].map(e => `<div><div class="big" style="font-size:36px">${D.entities[e[0]].clean}<small>/${D.entities[e[0]].source}</small></div><p class="muted" style="font-size:13px;margin-top:6px">${e[1]} imported</p></div>`).join('')}</div>
      </div>
    </div></div>
    <div class="foot"><a class="go" href="migration.html">The pipeline, reconciliation and every rejected row</a></div>
  </section>

  <section class="panel">
    <div class="eyebrow"><b>05</b> Custom module · roast_batch</div>
    <div class="fill"><div class="two">
      <div class="rv"><h2 class="t-xl">The one gap worth code.</h2>
        <p class="lead" style="margin-top:24px">Each roast records its green lot and supplier, kilograms in and out, yield, loss and cost. A roast cannot be closed without its green lot — the order is blocked, as test N-007 proves.</p>
        <ol class="rows" style="margin-top:28px">${[['Need', 'Roast loss and its cost, per batch and supplier'], ['Spec', 'Fields, formulas, one rule, acceptance criteria'], ['Build', `≈ 190 lines of Python · ${K.module_tests} Odoo tests pass`]].map((t, i) => `<li><span class="num">0${i + 1}</span><div><h3>${t[0]}</h3><p class="muted">${t[1]}</p></div></li>`).join('')}</ol></div>
      <div class="card rv" style="--d:.15s"><span class="label">Try it · prefilled with ${esc(B.name)} from the test run</span>
        <div class="grid2" style="margin-top:24px;gap:28px 36px">${[['cin', 'Green in, kg', B.qty_in_kg, .1], ['cout', 'Roasted out, kg', B.qty_out_kg, .1], ['cexp', 'Expected yield, %', B.expected_yield_pct, .1], ['ccost', 'Green cost, EUR/kg', B.green_cost_per_kg, .01]]
          .map(f => `<div class="field"><label for="${f[0]}">${f[1]}</label><input id="${f[0]}" type="number" step="${f[3]}" value="${f[2]}"></div>`).join('')}</div>
        <div class="grid4" id="calc" style="margin-top:32px;padding-top:24px;border-top:2px solid var(--green)"></div>
        <p class="muted" style="font-size:13.5px;margin-top:20px">Cost impact = (expected − actual yield) × kg in × green cost per kg.</p></div>
    </div></div>
  </section>

  <section class="panel">
    <div class="eyebrow"><b>06</b> Testing and go-live</div>
    <div class="fill"><div class="two top">
      <div class="rv"><div class="grid3 stagger">${[[K.tests_pass, 'passed', ''], [K.tests_fail, 'failed', ''], [K.tests_notrun, 'need Enterprise', 'red']].map(c => `<div><div class="big ${c[2]}" data-count="${c[0]}">0</div><p class="k" style="margin-top:10px">${c[1]}</p></div>`).join('')}</div>
        <p class="lead" style="margin-top:32px">Every result is written by the test run, not by hand. One real bug was found on the way — re-running the migration after go-live reset live stock — fixed and re-tested.</p>
        <ol class="rows" style="margin-top:28px">${[['21 Dec', 'UAT sign-off'], ['29 Dec', 'Data freeze'], ['31 Dec', 'Count, migrate, reconcile, go / no-go'], ['4 Jan', 'Go-live, then four weeks of hypercare']].map((t, i) => `<li style="grid-template-columns:80px 1fr"><span class="num" ${i === 3 ? '' : 'style="color:var(--b60)"'}>${t[0]}</span><h3 style="font-weight:${i === 3 ? 600 : 500}">${t[1]}</h3></li>`).join('')}</ol></div>
      <div class="card rv" style="--d:.15s"><span class="label">Key acceptance tests</span>
        <table class="tbl" style="margin-top:18px"><tbody>${['T-003', 'T-005', 'N-007', 'T-006', 'T-007', 'T-010', 'T-011', 'T-008'].map(id => `<tr><td class="m">${id}</td><td class="k">${esc(R[id].scenario)}</td><td style="text-align:right">${status(R[id].result)}</td></tr>`).join('')}</tbody></table></div>
    </div></div>
    <div class="foot"><a class="go" href="testing.html">All results, the issue log and the cut-over plan</a></div>
  </section>

  <section class="panel">
    <div class="eyebrow"><b>07</b> Deliverables</div>
    <div class="fill">
      <div class="two"><h2 class="t-xl rv">Six documents a client can use.</h2><p class="lead rv" style="--d:.1s">Two to four pages each. The design document, the test report and this site are generated from the run outputs, so they cannot drift from the evidence.</p></div>
      <div class="grid3 stagger">${[['D1', 'Business requirements', 'In French · as-is and to-be'], ['D2', 'Fit-gap analysis', 'Standard vs configuration vs code'], ['D3', 'Functional design', 'With the full configuration log'], ['D4', 'Test plan and UAT report', 'Results from the run'], ['D5', 'Go-live and support', 'Cut-over, go / no-go, hypercare'], ['D6', 'User guide', 'In French · one task per screen']]
        .map(d => `<a class="card" href="documents.html"><span class="num">${d[0]}</span><h3 class="t-m" style="margin-top:12px">${d[1]}</h3><p class="muted" style="font-size:14.5px;margin-top:6px">${d[2]}</p></a>`).join('')}</div>
    </div>
    <div class="foot"><a class="go" href="documents.html">Documents and evidence</a><a class="go" href="${window.SITE.REPO}" target="_blank" rel="noopener">Source code on GitHub</a></div>
  </section>`;

  const card = document.getElementById('stepcard');
  function step(i) {
    const s = STEPS[i];
    document.querySelectorAll('#strip button').forEach((b, k) => b.classList.toggle('on', k === i));
    card.innerHTML = `<div class="big" style="font-size:64px">${String(i + 1).padStart(2, '0')}</div><div><span class="label">${s[1]} · test ${s[3]}</span><h3 class="t-m" style="margin-top:8px">${s[0]} — ${esc(s[2])}</h3></div><div>${status(R[s[3]].result)}</div>`;
  }
  document.getElementById('strip').addEventListener('click', e => { const b = e.target.closest('button'); if (b) step(+b.dataset.i); });
  step(4);

  const v = id => +document.getElementById(id).value || 0;
  function calc() {
    const i = v('cin'), o = v('cout'), x = v('cexp'), c = v('ccost'), y = i ? Math.round(o / i * 10000) / 100 : 0, imp = i ? (x - y) / 100 * i * c : 0;
    document.getElementById('calc').innerHTML = [[y.toFixed(1) + ' %', 'yield'], [(i ? 100 - y : 0).toFixed(1) + ' %', 'roast loss'], [eur(i * c), 'batch cost, EUR'], [o > i ? 'refused' : eur(imp), o > i ? 'out exceeds in' : 'cost impact, EUR']]
      .map((m, k) => `<div><div style="font:600 clamp(22px,2vw,32px)/1 var(--font);letter-spacing:-.03em;${k === 3 ? 'color:var(--red)' : ''}">${m[0]}</div><p class="muted" style="font-size:12.5px;margin-top:8px">${m[1]}</p></div>`).join('');
  }
  document.querySelectorAll('.field input').forEach(el => el.addEventListener('input', calc)); calc();
  animate();
})();
