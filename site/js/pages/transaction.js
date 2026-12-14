(function () {
  const { D, esc, eur, R, shot, status, animate } = window.SITE, F = D.flow, B = F.batch;
  const S = [
    ['Quote', 'Sales', 'A B2B quotation at the customer’s own price.', `${F.customer} orders 100 × ${F.product}. The Horeca pricelist is on the customer, so the 8 % discount applies without anyone touching it.`, 'T-001', 'T-001_sales_order.png', [['Record', F.so], ['Pricelist', 'Horeca, −8 % on roasted coffee'], ['Net unit price', '23.92 EUR (list 26.00)']]],
    ['Confirm', 'Sales', 'Confirmed. The shelf is empty.', 'Odoo reserves what is in stock. There is none, so the delivery waits for production instead of failing.', 'T-002', null, [['Record', F.delivery], ['Finished stock', `${F.start_stock.finished} units`], ['Green coffee', `${F.start_stock.green_kg} kg Brazil Santos`], ['Reserved', '0 of 100, waiting']]],
    ['Replenish', 'Supply', 'Reordering rules make and buy.', 'The finished-goods rule creates a manufacturing order. That order needs green coffee the warehouse does not have, so the green-coffee rule creates a purchase.', 'T-003', 'T-003_manufacturing_order.png', [['Manufacturing order', `${F.mo}, 140 units`], ['Purchase order', `${F.po}, 707 kg`], ['Rules', 'min 10 / max 40 · min 300 / max 600']]],
    ['Receive', 'Supply', 'Green coffee arrives with its lot.', 'The lot printed on the bag is recorded at the door. A receipt of lot-tracked coffee cannot be validated without it.', 'T-004', 'T-004_receipt_with_lot.png', [['Record', F.receipt], ['Lot', F.green_lot_received], ['Location', 'WH/Stock/Café vert']]],
    ['Roast', 'Production', 'Roasted, weighed and costed.', 'The manufacturing order refused to close until a roast batch named its green lot. The batch is prefilled from what was consumed; the roaster corrects the weights from the scale.', 'T-005', 'T-005_roast_batch.png', [['Batch', B.name], ['In / out', `${B.qty_in_kg} kg / ${B.qty_out_kg} kg`], ['Yield', `${B.yield_pct.toFixed(1)} % (expected ${B.expected_yield_pct.toFixed(0)} %)`], ['Cost impact', `${eur(B.cost_impact)} EUR`]]],
    ['Deliver', 'Sales', 'Delivered with the finished lot.', 'The lot travels with the goods and is printed on the delivery slip and on the invoice.', 'T-011', 'T-011_delivery_lots.png', [['Record', F.delivery], ['Lot shipped', F.delivered_lots.map(l => `${l[0]} (${l[1]})`).join(', ')]]],
    ['Invoice', 'Accounting', 'Belgian VAT, applied by the rules.', 'Coffee is in the 6 % table; the Domestic fiscal position comes from the customer’s country.', 'T-006', 'T-006_customer_invoice.png', [['Record', F.invoice], ['Untaxed', '2,392.00 EUR'], ['VAT 6 %', '143.52 EUR'], ['Total', '2,535.52 EUR']]],
    ['Peppol', 'Accounting', 'Sent as a structured e-invoice.', 'Both parties are identified with scheme 0208 and their enterprise number. The UBL file is real. The exchange ran in demo mode, so it is reported as simulated until it is repeated in test mode.', 'T-007', null, [['Format', 'UBL · Peppol BIS Billing 3.0'], ['Identifiers', 'EAS 0208 + enterprise number'], ['Exchange', 'Simulated (demo mode)'], ['Next', 'Test mode on the Docker install']]],
    ['Paid', 'Accounting', 'Paid and reconciled.', 'The bank payment is registered against the invoice. Importing CODA bank statements is an Enterprise feature, validated separately.', 'T-009', null, [['Status', 'Paid'], ['Outstanding', '0.00 EUR'], ['CODA import', 'Enterprise trial']]],
    ['Trace', 'Quality', 'From the customer back to the bag.', 'A recall question answered in one chain: delivered lot, manufacturing order, roast batch, green lot, supplier.', 'T-011', null, F.trace[0].split(' -> ').slice(1).map((x, i) => [['Lot', 'Manufacturing order', 'Roast batch', 'Green lot', 'Supplier'][i] || '', x])]
  ];
  document.getElementById('page').innerHTML = `
  <section class="panel">
    <div class="eyebrow"><b>03</b> The transaction</div>
    <div class="fill"><div class="two"><h1 class="t-hero rv">One order,<br>ten steps.</h1>
      <p class="lead rv" style="--d:.1s">Played through the real database by the acceptance-test script. Each screen shows what happened, the checked result and the Odoo screen. Scroll, or jump to a step.</p></div>
      <nav class="strip stagger" aria-label="Steps">${S.map((s, i) => `<a href="#s${i + 1}"><span class="num">${String(i + 1).padStart(2, '0')}</span><span class="t">${s[0]}</span><span class="a">${s[1]}</span></a>`).join('')}</nav></div>
  </section>
  ${S.map((s, i) => `<section class="panel" id="s${i + 1}">
    <div class="eyebrow"><b>${String(i + 1).padStart(2, '0')}</b> ${s[0]} · ${s[1]}</div>
    <div class="fill"><div class="two">
      <div class="rv"><h2 class="t-xl">${s[2]}</h2><p class="lead" style="margin-top:24px">${esc(s[3])}</p>
        <div class="card" style="margin-top:32px"><div style="display:flex;justify-content:space-between;align-items:center"><span class="label">Test ${s[4]}</span>${status(R[s[4]].result)}</div>
          <dl class="kv" style="margin-top:14px">${s[6].map(f => `<div><dt>${esc(f[0])}</dt><dd>${esc(f[1])}</dd></div>`).join('')}</dl></div></div>
      <div class="rv" style="--d:.15s">${s[5] ? shot(s[5], `Odoo · ${s[0]}`) : `<div class="card"><span class="label">Recorded by the test run</span><p class="t-m" style="margin-top:16px;text-align:left">${esc(R[s[4]].actual)}</p></div>`}</div>
    </div></div>
    <div class="foot">${i < S.length - 1 ? `<a class="next" href="#s${i + 2}">Next · ${S[i + 1][0]} ↓</a>` : `<a class="go" href="migration.html">Next: how the data got in</a>`}<span class="muted" style="font-size:13px">${i + 1} / ${S.length}</span></div>
  </section>`).join('')}`;
  animate();
})();
