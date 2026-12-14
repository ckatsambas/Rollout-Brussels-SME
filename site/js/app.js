/* Go-Live Brussels — case study. One page, nine sections, every figure from window.GL (js/data.js). */
(function () {
  'use strict';
  const D = window.GL, K = D.kpis, F = D.flow, B = F.batch;
  const $ = (s, r = document) => r.querySelector(s), $$ = (s, r = document) => [...r.querySelectorAll(s)];
  const esc = v => String(v ?? '').replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
  const md = v => esc(v).replace(/`([^`]+)`/g, '<code>$1</code>').replace(/\*\*([^*]+)\*\*/g, '<b>$1</b>');
  const eur = (n, d = 2) => Number(n).toLocaleString('en-GB', { minimumFractionDigits: d, maximumFractionDigits: d });
  const R = Object.fromEntries(D.results.map(r => [r.id, r]));
  const res = r => r === 'PASS' ? '<span class="tag ok">Pass</span>' : r === 'FAIL' ? '<span class="tag bad">Fail</span>' : '<span class="tag warn">Enterprise · pending</span>';
  const arrow = d => `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="${d > 0 ? 'M5 12h14M13 6l6 6-6 6' : 'M19 12H5M11 6l-6 6 6 6'}"/></svg>`;
  const shot = (f, cap) => `<figure class="shot" data-zoom="assets/evidence/${f}" tabindex="0"><img src="assets/evidence/${f}" alt="${esc(cap)}" loading="lazy"><figcaption>${esc(cap)}</figcaption></figure>`;
  const head = (n, label, title, lead) => `<div class="g12 sec-head"><div class="c6"><span class="num">${n}</span><span class="label">${label}</span><h2>${title}</h2></div><p class="c6 lead">${lead}</p></div>`;

  /* ------------------------------------------------------------- transaction steps */
  const STEPS = [
    ['Quote', 'Sales', 'B2B quotation at the customer’s price', `${F.customer} orders 100 × ${F.product}. The Horeca pricelist applies automatically.`, F.so, 'T-001', 'T-001_sales_order.png', [['Pricelist', 'Horeca, −8 % on roasted coffee'], ['Net unit price', '23.92 EUR (list 26.00)']]],
    ['Confirm', 'Sales', 'Order confirmed, stock checked', 'Odoo reserves what exists. Nothing is on hand, so the delivery waits for production.', F.delivery, 'T-002', null, [['Finished stock', `${F.start_stock.finished} units`], ['Green coffee', `${F.start_stock.green_kg} kg Brazil Santos`]]],
    ['Replenish', 'Supply', 'Reordering rules make and buy', 'The finished-goods rule creates a manufacturing order; its demand for green coffee triggers a purchase to the supplier.', `${F.mo} · ${F.po}`, 'T-003', 'T-003_manufacturing_order.png', [['Manufacturing order', `${F.mo}, 140 units`], ['Purchase', `${F.po}, 707 kg at 7.40 EUR/kg`]]],
    ['Receive', 'Supply', 'Green coffee received with its lot', 'The lot printed on the bag is recorded at the door; a receipt cannot be validated without it.', F.receipt, 'T-004', 'T-004_receipt_with_lot.png', [['Lot', F.green_lot_received], ['Location', 'WH/Stock/Café vert']]],
    ['Roast', 'Production', 'Roast batch with yield and cost', 'The order refused to close until a roast batch named its green lot. The batch is prefilled from what was actually consumed.', B.name, 'T-005', 'T-005_roast_batch.png', [['Green in / roasted out', `${B.qty_in_kg} kg / ${B.qty_out_kg} kg`], ['Yield', `${B.yield_pct.toFixed(1)} % (expected ${B.expected_yield_pct.toFixed(0)} %)`], ['Cost impact', `${eur(B.cost_impact)} EUR on a ${eur(B.batch_cost)} EUR batch`]]],
    ['Deliver', 'Sales', 'Delivered with the finished lot', 'The finished lot is printed on the delivery slip and on the invoice.', F.delivery, 'T-011', 'T-011_delivery_lots.png', [['Lot shipped', F.delivered_lots.map(l => `${l[0]} (${l[1]})`).join(', ')], ['Status', 'Done']]],
    ['Invoice', 'Accounting', 'Invoice with Belgian VAT', 'Coffee falls in the 6 % table; the Domestic fiscal position is applied by country.', F.invoice, 'T-006', 'T-006_customer_invoice.png', [['Untaxed', '2,392.00 EUR'], ['VAT 6 %', '143.52 EUR'], ['Total', '2,535.52 EUR']]],
    ['Peppol', 'Accounting', 'Sent as Peppol BIS Billing 3.0', 'Both parties are identified with scheme 0208 and their enterprise number. The UBL file is real; the exchange ran in demo mode, so it is reported as simulated.', F.invoice, 'T-007', null, [['Format', 'UBL, Peppol BIS Billing 3.0'], ['Exchange', `Simulated (demo mode), state "${F.peppol.state}"`], ['Next', 'Repeat in test mode on the Docker install']]],
    ['Paid', 'Accounting', 'Payment reconciled', 'The payment is registered against the invoice. CODA statement import is an Enterprise feature and is tested separately.', F.invoice, 'T-009', null, [['Status', 'Paid, residual 0.00'], ['CODA import', 'Enterprise trial, week 4']]],
    ['Trace', 'Quality', 'From delivery back to the supplier', 'A recall question answered in one chain, from the lot on the delivery slip to the green coffee bag and its importer.', F.trace[0].split(' -> ')[0], 'T-011', null, [['Chain', F.trace[0].replace(/ -> /g, ' → ')]]]
  ];
  let cur = 4;

  /* ------------------------------------------------------------- sections */
  const S = [];
  S.push(['top', 'Overview', () => `
  <header class="mast">
    <div class="kicker"><span class="dot"></span>Case study P-06 <span>·</span> Odoo implementation <span>·</span> Belgium</div>
    <h1>Taking a Brussels coffee roaster from Excel to <em>Odoo&nbsp;19</em></h1>
    <p class="lead">An end-to-end implementation for a 25-person SME: requirements, fit-gap against standard Odoo, Belgian localization with Peppol e-invoicing, a reconciled data migration, one small custom module, tests and a go-live plan. Every result below comes from a real ${esc(D.project.odoo)} database.</p>
    <div class="facts"><div class="g12">
      ${[['Client', 'Torréfaction Bruxelloise SRL (fictional)<br>Roaster and B2B wholesaler'], ['Role', 'Functional consultant / business analyst'], ['Scope', 'Sales, purchase, inventory, manufacturing, Belgian accounting, migration'], ['Platform', 'Odoo 19.0 Community; Enterprise trial for CODA and VAT return'], ['Period', 'December 2026, five weeks part-time'], ['Author', 'Christos Katsampas']]
        .map(f => `<dl class="c2" style="grid-column:span 2"><dt>${f[0]}</dt><dd>${f[1]}</dd></dl>`).join('')}
    </div></div>
    <div class="metrics">
      <div class="metric ok"><b>${K.tests_pass}<small>/ ${K.tests_pass + K.tests_fail + K.tests_notrun}</small></b><span>acceptance tests passed</span><em>${K.tests_fail} failed · ${K.tests_notrun} need Enterprise</em></div>
      <div class="metric ok"><b>${K.defects_caught}<small>/ ${K.defects_total}</small></b><span>data defects caught</span><em>injected on purpose</em></div>
      <div class="metric"><b>100<small>%</small></b><span>stock value reconciled</span><em>${eur(K.stock_value, 0)} EUR</em></div>
      <div class="metric"><b>${K.rerun_created}</b><span>duplicates on re-run</span><em>first run created ${K.first_created}</em></div>
      <div class="metric roast"><b>${B.yield_pct.toFixed(1)}<small>%</small></b><span>roast yield measured</span><em>vs ${B.expected_yield_pct.toFixed(0)} % expected</em></div>
      <div class="metric"><b>${K.customisations}</b><span>customisations</span><em>rest is standard + ${K.config_settings} settings</em></div>
    </div>
  </header>`]);

  S.push(['context', 'Context', () => `${head('01', 'Context', 'The business and why it had to change', 'The client buys green coffee, roasts and packs it, and sells mostly to cafés, restaurants and offices. Since 1 January 2026, B2B invoices between Belgian VAT-registered companies must be structured e-invoices, and that deadline exposed everything else.')}
    <div class="g12">
      <div class="c6 box"><span class="sub">Before</span><ul class="list">
        ${[['Invoices', 'PDFs by e-mail; customers now expect Peppol'], ['Stock', 'Kept in Excel and wrong; green coffee runs out without warning'], ['Traceability', 'No link between green lot, roast and delivery'], ['Cost', 'Roasting loss (~16 % of weight) never measured, so cost is guessed'], ['Bank', 'Reconciled by hand from statements']]
          .map((p, i) => `<li><span class="i">0${i + 1}</span><div><b>${p[0]}.</b> ${p[1]}</div></li>`).join('')}</ul></div>
      <div class="c6 box"><span class="sub">After, in Odoo</span><ul class="list">
        ${[['Invoices', 'Peppol BIS 3.0 from the invoice, with 6 %/21 % VAT and fiscal positions'], ['Stock', 'Reordering rules create the manufacturing and purchase orders'], ['Traceability', 'Lots on every bag, roast and delivery, traceable in one chain'], ['Cost', 'Every roast records yield, loss and its cost against the expected 84 %'], ['Bank', 'CODA statements imported and matched (Enterprise)']]
          .map((p, i) => `<li><span class="i">0${i + 1}</span><div><b>${p[0]}.</b> ${p[1]}</div></li>`).join('')}</ul></div>
    </div>`]);

  S.push(['approach', 'Fit-gap', () => {
    const cls = r => /Enterprise/.test(r.Edition) ? 'Enterprise' : /Yes/.test(r.Customisation) ? 'Custom' : /^Fit/.test(r['Decision and evidence']) ? 'Standard' : 'Configuration';
    const tg = { Standard: 'ok', Configuration: 'brand', Custom: 'roast', Enterprise: 'warn' };
    const keys = ['All', 'Standard', 'Configuration', 'Custom', 'Enterprise'];
    return `${head('02', 'Approach', 'Standard first, checked in the code', 'Each requirement was classified against Odoo 19.0 itself, by reading the source and testing in the database, not from memory. Code was written only where standard and configuration fall short and the business case is clear.')}
    <div class="toolbar"><div class="seg" id="fg">${keys.map((k, i) => `<button class="${i ? '' : 'on'}" data-k="${k}">${k}<span class="c">${i ? D.fitgap.filter(r => cls(r) === k).length : D.fitgap.length}</span></button>`).join('')}</div><span class="small">Source: D2 Fit-gap analysis</span></div>
    <div class="table"><table><thead><tr><th>ID</th><th>Requirement</th><th>Classification</th><th>How it is met</th><th>Edition</th></tr></thead><tbody>
      ${D.fitgap.map(r => `<tr data-c="${cls(r)}"><td class="id">${esc(r.ID)}</td><td class="k">${md(r.Requirement)}</td><td><span class="tag ${tg[cls(r)]}">${cls(r)}</span></td><td>${md(r['Decision and evidence'])}<span class="s">${md(r.Configuration)}</span></td><td>${md(r.Edition)}</td></tr>`).join('')}
    </tbody></table></div>
    <div class="g12" style="margin-top:var(--s4)"><div class="c12 box"><div class="g12"><div class="c4"><span class="sub">A decision not to customise</span><h3>Roast loss stays standard</h3></div>
      <p class="from5 body">Modelling the 16 % weight loss as a by-product on the bill of materials was the obvious idea. I rejected it: the loss is water and chaff that never exists as stock, and a fake by-product would distort inventory valuation. Standard Odoo already handles it when the BoM consumes 1.19 kg of green coffee per roasted kilo and the roaster records the real weight. What standard lacks is only the comparison — yield against expected and its cost — so that is all the custom module adds.</p></div></div></div>`;
  }]);

  S.push(['flow', 'Transaction', () => `${head('03', 'Transaction', 'One order, end to end', 'The business transaction from the brief, run through the real database by the acceptance-test script. Select a step to see the record, the checked result and the Odoo screen.')}
    <div class="track" id="track">${STEPS.map((s, i) => `<button data-i="${i}"><span class="n">${String(i + 1).padStart(2, '0')}</span><span class="t">${s[0]}</span><span class="a">${s[1]}</span></button>`).join('')}</div>
    <div id="detail" class="detail"></div>`]);

  S.push(['migration', 'Migration', () => {
    const E = D.entities, ents = Object.keys(E), rc = D.recon, tot = k => ents.reduce((a, e) => a + E[e][k], 0);
    const names = { customers: 'Customers', suppliers: 'Suppliers', products: 'Products', inventory: 'Opening stock lines', open_invoices: 'Open invoices', opening_balances: 'Trial balance lines' };
    const rents = [...new Set(D.rejected.map(r => r.entity))];
    return `${head('04', 'Data migration', 'Six messy spreadsheets in, a reconciled database out', `The legacy Excel files were generated with ${K.defects_total} defects planted on purpose — mixed VAT formats, ambiguous decimals, duplicates, invalid tax rates — so the pipeline’s catch rate is measured instead of claimed.`)}
    <div class="pipe">${[['Extract', 'Every row kept with its file and row number'], ['Clean', 'VAT, names, decimals, dates, units, terms'], ['Validate', 'Mod-97 VAT, tax rates, lots, totals, duplicates'], ['Map', 'mapping.yaml to Odoo models and fields'], ['Import', 'Upsert on external IDs, so re-runs never duplicate'], ['Reconcile', 'Counts, stock value, open items, trial balance']].map((p, i) => `<div><span class="n">0${i + 1}</span><h3>${p[0]}</h3><p>${p[1]}</p></div>`).join('')}</div>
    <div class="g12" style="margin-top:var(--s4)">
      <div class="c7 table"><table><thead><tr><th>Entity</th><th class="n">Source</th><th class="n">Imported</th><th class="n">Rejected</th><th class="n">Merged</th><th class="n">Flagged</th></tr></thead><tbody>
        ${ents.map(e => `<tr><td class="k">${names[e]}</td>${['source', 'clean', 'rejected', 'merged', 'flagged'].map(k => `<td class="n">${E[e][k]}</td>`).join('')}</tr>`).join('')}
        <tr><td class="k">Total</td>${['source', 'clean', 'rejected', 'merged', 'flagged'].map(k => `<td class="n k">${tot(k)}</td>`).join('')}</tr></tbody></table></div>
      <div class="c5 box"><span class="sub">Defect catch rate</span><div style="display:flex;align-items:baseline;gap:12px"><b style="font:600 56px/1 var(--font);letter-spacing:-.03em;color:var(--ok)">${K.defects_caught}/${K.defects_total}</b><span class="body">caught, 0 false alarms</span></div>
        <p class="body" style="margin-top:var(--s3)">Every rejected row comes with the rule it broke and a suggested fix the client can act on. A second run on the same files created ${K.rerun_created} records; the first created ${K.first_created}.</p>
        <p class="small" style="margin-top:var(--s2)"><code>pipeline.py --dry-run</code> previews the import without writing to Odoo.</p></div>
    </div>
    <h3 style="margin:var(--s6) 0 var(--s3)">Does Odoo match the legacy books?</h3>
    <div class="g12">
      ${[['Opening stock', 'ok', 'Matches', [['Cleaned legacy count', eur(rc.stock_value_legacy)], ['In Odoo', eur(rc.stock_value_odoo)], ['Trial balance', eur(rc.tb_stock)]], ['Gap explained by rejected rows', eur(rc.tb_stock - rc.stock_value_odoo)]],
         ['Receivables', 'warn', 'Gap explained', [['Open invoices in Odoo', eur(rc.ar_odoo)], ['Trial balance 400000', eur(rc.ar_tb)]], ['= three invoices rejected by the rules', eur(rc.rejected_ar)]],
         ['Suspense account', 'warn', 'Client action', [['Payables vs trial balance', '0.00'], ['Balance on 499000', eur(rc.suspense)]], ['Clears once the three invoices are fixed', '→ re-run']]]
        .map(c => `<div class="c4 box"><div class="status"><h3>${c[0]}</h3><span class="tag ${c[1]}">${c[2]}</span></div><dl class="kv">${c[3].map(l => `<dt>${l[0]}</dt><dd class="num">${l[1]}</dd>`).join('')}<dt class="total">${c[4][0]}</dt><dd class="num total">${c[4][1]}</dd></dl></div>`).join('')}
    </div>
    <div class="toolbar" style="margin-top:var(--s6)"><h3>Rejected rows</h3><div class="seg" id="rj">${['all', ...rents].map((e, i) => `<button class="${i ? '' : 'on'}" data-e="${e}">${e === 'all' ? 'All' : names[e]}<span class="c">${e === 'all' ? D.rejected.length : D.rejected.filter(r => r.entity === e).length}</span></button>`).join('')}</div></div>
    <div class="table"><table><thead><tr><th>Source</th><th>Record</th><th>Problem</th><th>Rule</th><th>Suggested fix</th></tr></thead><tbody id="rjb"></tbody></table></div>`;
  }]);

  S.push(['module', 'Module', () => `${head('05', 'Custom module', 'Roast batch traceability', 'The one gap, handed over the way a developer should receive it: business need, functional specification, acceptance criteria, then code and tests. It installs on Community.')}
    <div class="g12">
      <div class="c5 box stack">
        <div><span class="sub">What it records</span><p class="body">For every roast: green lot and supplier (taken from the lot’s receipt), roaster, date, kilograms in and out, yield, loss, batch cost and the cost impact against the expected yield.</p></div>
        <div><span class="sub">The rule</span><p class="body">A roasted-coffee manufacturing order cannot be marked done without a batch that names its green coffee lot. Roasted weight cannot exceed green weight.</p></div>
        <div><span class="sub">Cost impact</span><p class="body">(expected yield − actual yield) × kg in × green cost per kg. Positive means money lost to extra roasting loss.</p></div>
        <div style="display:flex;gap:8px;flex-wrap:wrap"><span class="tag ok">${K.module_tests} Odoo tests pass</span><span class="tag mute">≈ 190 lines of Python</span><span class="tag mute">Community 19.0</span></div>
      </div>
      <div class="c7 box"><span class="sub">Try the formula · prefilled with ${esc(B.name)} from the test run</span>
        <div class="calc">${[['cin', 'Green in (kg)', B.qty_in_kg, .1], ['cout', 'Roasted out (kg)', B.qty_out_kg, .1], ['cexp', 'Expected yield (%)', B.expected_yield_pct, .1], ['ccost', 'Green cost (EUR/kg)', B.green_cost_per_kg, .01]]
          .map(f => `<div><label for="${f[0]}">${f[1]}</label><input id="${f[0]}" type="number" step="${f[3]}" value="${f[2]}"></div>`).join('')}</div>
        <div class="out" id="cout2"></div></div>
      <div class="c6">${shot('T-005_roast_batch.png', 'Roast batch record in Odoo')}</div>
      <div class="c6">${shot('T-005_roast_yield_pivot.png', 'Yield analysis by supplier and roaster')}</div>
    </div>`]);

  S.push(['tests', 'Testing', () => `${head('06', 'Testing', `${K.tests_pass} passed, ${K.tests_fail} failed, ${K.tests_notrun} waiting for Enterprise`, `Every result below was written by the test run, not by hand. Underneath sit ${esc(K.rule_tests)} unit tests on the migration rules and ${K.module_tests} module tests.`)}
    <div class="toolbar"><div class="seg" id="ts">${['All', 'Business flow', 'Negative', 'Enterprise'].map((k, i) => `<button class="${i ? '' : 'on'}" data-t="${k}">${k}</button>`).join('')}</div><span class="small">Source: D4 Test plan and UAT report</span></div>
    <div class="table"><table><thead><tr><th>ID</th><th>Scenario</th><th>Expected</th><th>Result from the run</th><th>Status</th></tr></thead><tbody>
      ${D.results.map(r => `<tr data-t="${r.result === 'NOT RUN' ? 'Enterprise' : r.id[0] === 'T' ? 'Business flow' : 'Negative'}"><td class="id">${esc(r.id)}</td><td class="k">${esc(r.scenario)}</td><td>${esc(r.expected)}</td><td>${esc(r.actual)}</td><td>${res(r.result)}</td></tr>`).join('')}
    </tbody></table></div>
    <h3 style="margin:var(--s6) 0 var(--s3)">Issues found and how they were handled</h3>
    <div class="table"><table><thead><tr><th>ID</th><th>Issue</th><th>Resolution</th><th>Status</th></tr></thead><tbody>
      ${D.issues.map(i => `<tr><td class="id">${esc(i['#'])}</td><td>${md(i.Issue)}<span class="s">Found in ${md(i['Found in'])}</span></td><td>${md(i.Resolution)}</td><td><span class="tag ${/Closed/.test(i.Status) ? 'ok' : 'warn'}">${/Closed/.test(i.Status) ? 'Closed' : 'Open'}</span></td></tr>`).join('')}
    </tbody></table></div>`]);

  S.push(['golive', 'Go-live', () => `${head('07', 'Go-live', 'Cut-over on 31 December, live on 4 January', 'A data freeze, a final count, the migration with its reconciliation, a production smoke test and a go/no-go decision against written criteria. Then four weeks of hypercare.')}
    <div class="g12">
      <div class="c7 box"><span class="sub">Cut-over timeline</span><ol class="tl">${D.timeline.map(t => `<li class="${/Go-live|freeze/i.test(t.Step) ? 'key' : ''}"><span class="w">${md(t.When)}</span><div><div class="what">${md(t.Step)}</div><div class="who">${md(t.Owner)} · done when: ${md(t['Done when'])}</div></div></li>`).join('')}</ol></div>
      <div class="c5 stack">
        <div class="box"><span class="sub">Go / no-go criteria</span><ul class="list">${D.gonogo.map(g => `<li><span class="i">${String(g['#']).padStart(2, '0')}</span><div><b>${md(g.Criterion)}.</b> ${md(g['Go if']).replace('✅', 'reconciled')}</div></li>`).join('')}</ul></div>
        <div class="box"><span class="sub">Hypercare</span><p class="body">Week 1 on site three days for the first Peppol invoices and roasts. Week 2 tunes reordering rules and runs the first CODA reconciliation. Weeks 3–4 cover the first VAT close and a yield review with the owner. Fallback on a no-go: one more week on the legacy tools, then a clean re-run.</p></div>
      </div>
    </div>`]);

  const DOCS = [['D1', 'Business requirements', 'Needs, current pains, as-is and to-be processes, regulatory scope. In French.', 'D1_BRD_fr'],
    ['D2', 'Fit-gap analysis', 'Standard, configuration or code for every requirement, with the edition checked.', 'D2_fit_gap'],
    ['D3', 'Functional design', 'Design per process, the module specification and the full configuration log.', 'D3_FDD_and_config_log'],
    ['D4', 'Test plan and UAT report', 'Results from the run, issue log and recommendation.', 'D4_test_plan_and_UAT_report'],
    ['D5', 'Go-live and support', 'Cut-over plan, data freeze, go/no-go and hypercare.', 'D5_golive_support_plan'],
    ['D6', 'User guide', 'One task per screen, per role, plus the training plan. In French.', 'D6_guide_utilisateur_fr'],
    ['ENV', 'Environments and sources', 'What was validated in Community versus Enterprise, and why.', 'environments']];
  S.push(['docs', 'Documents', () => `${head('08', 'Deliverables', 'Documents and evidence', 'Short, usable client documents of two to four pages each, and the screens captured during the test run.')}
    <div class="docs">${DOCS.map(d => `<div class="box doc"><span class="code">${d[0]}</span><h3>${d[1]}</h3><p>${d[2]}</p><div class="links"><a href="docs/${d[3]}.pdf" target="_blank" rel="noopener">PDF</a><a href="docs/${d[3]}.md" target="_blank" rel="noopener">Markdown</a></div></div>`).join('')}
      <div class="box doc"><span class="code">CODE</span><h3>Repository</h3><p>Configuration scripts, migration pipeline, custom module and the acceptance-test runner.</p><div class="links"><span class="small">Link added at publication</span></div></div></div>
    <h3 style="margin:var(--s6) 0 var(--s3)">Screens from the test run</h3>
    <div class="gallery">${[['T-001_sales_order', 'Sales order'], ['T-003_manufacturing_order', 'Manufacturing order'], ['T-003_purchase_order', 'Purchase order'], ['T-004_receipt_with_lot', 'Receipt with lot'], ['T-006_customer_invoice', 'Customer invoice'], ['T-011_delivery_lots', 'Delivery with lot'], ['CFG_reordering_rules', 'Reordering rules'], ['CFG_customer_peppol', 'Customer with Peppol']].map(s => shot(s[0] + '.png', s[1])).join('')}</div>
    <footer><span>Christos Katsampas · Go-Live Brussels · ${esc(D.project.odoo)}</span><span>Client, people and amounts are fictional. Test results come from real runs.</span></footer>`]);

  /* ------------------------------------------------------------- render */
  $('#app').innerHTML = S.map(s => `<section class="sec" id="${s[0]}"${s[0] === 'top' ? ' style="padding-top:0"' : ''}>${s[2]()}</section>`).join('');
  $('#index').innerHTML = S.map((s, i) => `<a href="#${s[0]}" data-s="${s[0]}"><span class="n">${String(i).padStart(2, '0')}</span><span class="t">${s[1]}</span></a>`).join('');

  function detail() {
    const s = STEPS[cur], r = R[s[5]];
    $$('#track button').forEach((b, i) => { b.classList.toggle('on', i === cur); b.classList.toggle('done', i < cur); });
    $('#detail').innerHTML = `<div class="g12">
      <div class="c5 box"><span class="sub">Step ${cur + 1} of ${STEPS.length} · ${esc(s[1])}</span><h3>${esc(s[2])}</h3>
        <p class="body" style="margin-top:12px">${esc(s[3])}</p>
        <div class="meta"><code>${esc(s[4])}</code>${res(r.result)}<span class="small">Test ${s[5]}</span></div>
        <dl class="kv">${s[7].map(f => `<dt>${esc(f[0])}</dt><dd>${esc(f[1])}</dd>`).join('')}</dl>
        <div class="nav2"><button class="btn" data-go="-1">${arrow(-1)}Previous</button><button class="btn primary" data-go="1">Next${arrow(1)}</button></div></div>
      <div class="c7">${s[6] ? shot(s[6], `${s[5]} · ${s[2]}`) : `<div class="placeholder"><div><span class="sub">Recorded by the test run</span><p class="body" style="max-width:46ch">${esc(r.actual)}</p></div></div>`}</div></div>`;
  }
  detail();

  const filter = (seg, rows, attr, all) => $(seg).addEventListener('click', e => { const b = e.target.closest('button'); if (!b) return;
    $$(seg + ' button').forEach(x => x.classList.toggle('on', x === b)); const v = Object.values(b.dataset)[0];
    $$(rows).forEach(tr => tr.hidden = v !== all && tr.dataset[attr] !== v); });
  filter('#fg', 'tr[data-c]', 'c', 'All');
  filter('#ts', 'tr[data-t]', 't', 'All');
  const rj = e => { $('#rjb').innerHTML = D.rejected.filter(r => e === 'all' || r.entity === e).map(r => `<tr><td class="id">${esc(r.file.replace('.xlsx', ''))} · ${esc(r.row)}</td><td class="k">${esc(r.key || '—')}</td><td>${esc(r.field)}: <code>${esc(r.value || 'empty')}</code></td><td><span class="tag bad">${esc(r.rule.replace(/_/g, ' '))}</span></td><td>${esc(r.suggested_fix)}</td></tr>`).join(''); };
  rj('all');
  $('#rj').addEventListener('click', e => { const b = e.target.closest('button'); if (!b) return; $$('#rj button').forEach(x => x.classList.toggle('on', x === b)); rj(b.dataset.e); });

  const calc = () => { const v = id => +$('#' + id).value || 0, i = v('cin'), o = v('cout'), x = v('cexp'), c = v('ccost'), y = i ? Math.round(o / i * 10000) / 100 : 0, imp = i ? (x - y) / 100 * i * c : 0;
    $('#cout2').innerHTML = `<div><b>${y.toFixed(1)} %</b><span>yield</span></div><div><b>${(i ? 100 - y : 0).toFixed(1)} %</b><span>roast loss</span></div><div><b>${eur(i * c)}</b><span>batch cost, EUR</span></div><div><b style="color:${o > i ? 'var(--bad)' : imp > 0 ? 'var(--roast)' : 'var(--ok)'}">${o > i ? 'refused' : eur(imp)}</b><span>${o > i ? 'out exceeds in' : 'cost impact, EUR'}</span></div>`; };
  $$('.calc input').forEach(x => x.addEventListener('input', calc)); calc();

  document.addEventListener('click', e => {
    const t = e.target.closest('#track button'); if (t) { cur = +t.dataset.i; detail(); return; }
    const g = e.target.closest('[data-go]'); if (g) { cur = (cur + +g.dataset.go + STEPS.length) % STEPS.length; detail(); return; }
    const z = e.target.closest('[data-zoom]'); if (z) { zoom(z); return; }
    if (e.target.classList.contains('modal-bg') || e.target.closest('[data-close]')) $('.modal-bg')?.remove();
  });
  document.addEventListener('keydown', e => { if (e.key === 'Escape') $('.modal-bg')?.remove(); if (e.key === 'Enter' && e.target.matches('[data-zoom]')) zoom(e.target); });
  function zoom(z) { const m = document.createElement('div'); m.className = 'modal-bg';
    m.innerHTML = `<div class="modal" role="dialog" aria-modal="true"><div class="bar"><span>${esc(z.querySelector('figcaption').textContent)}</span><button class="btn" data-close>Close</button></div><img src="${z.dataset.zoom}" alt=""></div>`;
    document.body.appendChild(m); m.querySelector('[data-close]').focus(); }

  const io = new IntersectionObserver(es => es.forEach(en => { if (en.isIntersecting) $$('#index a').forEach(a => a.classList.toggle('on', a.dataset.s === en.target.id)); }), { rootMargin: '-45% 0px -50% 0px' });
  $$('section.sec').forEach(s => io.observe(s));
})();
