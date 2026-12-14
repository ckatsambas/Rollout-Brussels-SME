(function () {
  const { D, esc, eur, R, shot, reveal } = window.SITE, F = D.flow, B = F.batch;
  const S = [
    ['Quote', 'Sales', 'A B2B quotation at the customer’s own price.', `${F.customer} orders 100 × ${F.product}. The Horeca pricelist is on the customer, so the 8 % discount applies without anyone touching it.`, 'T-001', 'T-001_sales_order.png', [['Record', F.so], ['Pricelist', 'Horeca, −8 % on roasted coffee'], ['Net unit price', '23.92 EUR (list 26.00)']]],
    ['Confirm', 'Sales', 'Confirmed. The shelf is empty.', 'Odoo reserves what is in stock. There is none, so the delivery waits for production instead of failing.', 'T-002', null, [['Record', F.delivery], ['Finished stock', `${F.start_stock.finished} units`], ['Green coffee', `${F.start_stock.green_kg} kg Brazil Santos`]]],
    ['Replenish', 'Supply', 'Reordering rules make and buy.', 'The finished-goods rule creates a manufacturing order. That order needs green coffee the warehouse does not have, so the green-coffee rule creates a purchase.', 'T-003', 'T-003_manufacturing_order.png', [['Manufacturing order', `${F.mo}, 140 units`], ['Purchase order', `${F.po}, 707 kg at 7.40 EUR/kg`], ['Rules', 'min 10 / max 40 and min 300 / max 600']]],
    ['Receive', 'Supply', 'Green coffee arrives with its lot.', 'The lot printed on the bag is recorded at the door. A receipt of lot-tracked coffee cannot be validated without it.', 'T-004', 'T-004_receipt_with_lot.png', [['Record', F.receipt], ['Lot', F.green_lot_received], ['Location', 'WH/Stock/Café vert']]],
    ['Roast', 'Production', 'Roasted, weighed and costed.', 'The manufacturing order refused to close until a roast batch named its green lot. The batch is prefilled from what was consumed; the roaster corrects the weights from the scale.', 'T-005', 'T-005_roast_batch.png', [['Batch', B.name], ['In / out', `${B.qty_in_kg} kg / ${B.qty_out_kg} kg`], ['Yield', `${B.yield_pct.toFixed(1)} % against ${B.expected_yield_pct.toFixed(0)} %`], ['Cost impact', `${eur(B.cost_impact)} EUR on ${eur(B.batch_cost)} EUR`]]],
    ['Deliver', 'Sales', 'Delivered with the finished lot.', 'The lot travels with the goods and is printed on the delivery slip and on the invoice.', 'T-011', 'T-011_delivery_lots.png', [['Record', F.delivery], ['Lot shipped', F.delivered_lots.map(l => `${l[0]} (${l[1]})`).join(', ')]]],
    ['Invoice', 'Accounting', 'Belgian VAT, applied by the rules.', 'Coffee is in the 6 % table; the Domestic fiscal position comes from the customer’s country.', 'T-006', 'T-006_customer_invoice.png', [['Record', F.invoice], ['Untaxed', '2,392.00 EUR'], ['VAT 6 %', '143.52 EUR'], ['Total', '2,535.52 EUR']]],
    ['Peppol', 'Accounting', 'Sent as a structured e-invoice.', 'Both parties are identified with scheme 0208 and their enterprise number. The UBL file is real. The exchange ran in demo mode, so it is reported as simulated until it is repeated in test mode.', 'T-007', null, [['Format', 'UBL · Peppol BIS Billing 3.0'], ['Exchange', 'Simulated (demo mode)'], ['Next', 'Test mode on the Docker install']]],
    ['Paid', 'Accounting', 'Paid and reconciled.', 'The bank payment is registered against the invoice. Importing CODA bank statements is an Enterprise feature, validated separately.', 'T-009', null, [['Status', 'Paid, nothing outstanding'], ['CODA import', 'Enterprise trial']]],
    ['Trace', 'Quality', 'From the customer back to the bag.', 'A recall question answered in one chain: delivered lot, manufacturing order, roast batch, green lot, supplier.', 'T-011', null, [['Chain', F.trace[0].split(' -> ').slice(1).join(' → ')]]]
  ];
  const scheme = i => i % 2 ? 'on-green' : 'on-bone';
  document.getElementById('page').innerHTML = `
  <section class="panel on-green">
    <div class="eyebrow"><b>04</b> The transaction</div>
    <div class="fill"><h1 class="t-hero">One order,<br>ten steps.</h1>
      <p class="lead dim" style="margin-top:40px">Played through the real database by the acceptance-test script. Each step below shows what happened, the checked result and the Odoo screen. Scroll, or jump:</p></div>
    <nav class="strip hair" aria-label="Steps">${S.map((s, i) => `<a class="hair" href="#${i + 1}"><span class="n">${String(i + 1).padStart(2, '0')}</span><span class="t">${s[0]}</span><span class="a">${s[1]}</span></a>`).join('')}</nav>
  </section>
  ${S.map((s, i) => `<section class="panel ${i % 2 ? 'on-green' : 'on-bone'}" id="${i + 1}">
    <div class="eyebrow"><b>${String(i + 1).padStart(2, '0')}</b> ${s[0]} · ${s[1]} <span style="margin-left:auto"><span class="tag ${R[s[4]].result === 'PASS' ? 'green' : 'solid'}" style="${i % 2 ? 'background:var(--bone);color:var(--green);border-color:var(--bone)' : ''}">${R[s[4]].result === 'PASS' ? 'Pass' : 'Pending'} · ${s[4]}</span></span></div>
    <div class="fill"><div class="stepgrid">
      <div><h2 class="t-l">${s[2]}</h2><p class="lead dim" style="margin-top:28px">${esc(s[3])}</p>
        <dl class="kv">${s[6].map(f => `<div class="hair"><dt class="dim">${esc(f[0])}</dt><dd>${esc(f[1])}</dd></div>`).join('')}</dl></div>
      <div>${s[5] ? shot(s[5], `Odoo · ${s[0]}`) : `<div class="hair" style="border:1px solid;padding:40px"><p class="eyebrow dim" style="font-size:12px">Recorded by the test run</p><p class="t-m" style="margin-top:20px">${esc(R[s[4]].actual)}</p></div>`}</div>
    </div></div>
    <div class="foot">${i < S.length - 1 ? `<a class="next" href="#${i + 2}">Next · ${S[i + 1][0]} ↓</a>` : `<a class="go" href="migration.html">Next: how the data got in</a>`}<span class="dim" style="font-size:13px">${i + 1} / ${S.length}</span></div>
  </section>`).join('')}`;
  document.head.insertAdjacentHTML('beforeend', `<style>
    .stepgrid { display:grid; grid-template-columns: minmax(0,5fr) minmax(0,7fr); gap: clamp(32px,5vw,96px); align-items:center; }
    .kv { margin-top: 40px; } .kv > div { display:grid; grid-template-columns: 180px 1fr; gap: 16px; padding: 14px 0; border-top: 1px solid; }
    .kv dd { font-weight: 600; }
    @media (max-width: 1000px) { .stepgrid { grid-template-columns: 1fr; } }</style>`);
  reveal();
})();
